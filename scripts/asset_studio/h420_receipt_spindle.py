"""H420 / Neri: home receipt spindle for pre-punched paper slips.
Class/morphology reference: Juvale Check Spindle with guard cap, B07H4HZM4R,
https://juvale.com/products/b07h4hzm4r
Original olive terracotta guard with its own built-in storage well, solid warm
oak base and smooth rounded post. Non-sharp storage model for pre-punched slips.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|hero-wide|detail|use|parked [px] [spp]
"""
import math,re,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H420"
BASE="01 Hand finished oval oak base"
POST="02 Rounded smooth receipt post"
FERRULE="03 Through seated satin bronze ferrule"
CAP="04 Removable olive guard cap"
PAD="05 Recessed charcoal desk pad"
KEY="Park protective cap at loading dock"
WOOD="Natural olive oak"
METAL="Quiet warm satin bronze"
STEEL="Satin round steel"
GUARD="Olive silicone grip"
RUB="Charcoal cork rubber"
AX=(-8.30,8.55)
DOCK=(23.25,-11.04)
PR=2.225
CAPR=2.463
TIP=122.60
ROOF=123.24
MOUTH=113.17
DOCK_FLOOR=9.18
LIFT=np.array([DOCK[0]-AX[0],DOCK[1]-AX[1],DOCK_FLOOR+.19-MOUTH])

def plain(name,color,rough,metal=0.):
    a=bpy.data.materials.new(name);a.diffuse_color=(*color,1);a.use_nodes=True
    N=a.node_tree.nodes.get("Principled BSDF").inputs
    N["Base Color"].default_value=(*color,1);N["Roughness"].default_value=rough;N["Metallic"].default_value=metal
    return a

def wood(out):
    rng=np.random.default_rng(420554)
    n=RESOLUTION;u=(np.arange(n,dtype=np.float32)+.5)/n
    X,Y=u[None,:],u[:,None]
    m=lattice(rng,23);f=lattice(rng,127);s=lattice(rng,693)
    drift=.031*np.sin(math.tau*(1.3*X+.21))+.013*np.cos(math.tau*(.8*X+Y*1.53))
    growth=np.sin(math.tau*(31*(Y+drift)+.17*m))
    dark=np.exp(-7.9*np.abs(np.sin(math.tau*(68*(Y+drift)+.3*m))))*(.49+.51*f)
    C=(1+.087*growth+.052*m+.033*f-.042*dark)[...,None]*np.array([.555,.397,.243],np.float32)
    return material(out,WOOD,C,.505+.035*f+.026*dark,.0084*growth-.0077*dark+.0017*s,85.3)

def polar(profile,center=(0.,0.),n=124):
    t=np.arange(n)*math.tau/n
    X=np.cos(t);Y=np.sin(t)
    D=[]
    for s,z in profile:
        D.append(np.c_[center[0]+s*X,center[1]+s*Y,np.full(n,z)])
    return np.asarray(D)

def rippled_base(profile):
    n=164;t=np.arange(n)*math.tau/n;A=[]
    for a,b,z in profile:
        c,s=np.cos(t),np.sin(t)
        x=a*c*(1+.058*np.sin(2*t+.33)+.018*np.cos(3*t))
        y=b*s*(1+.042*np.cos(3*t-.79))+.066*a*c
        A.append(np.c_[x,y,np.full(n,z)])
    return np.asarray(A)

def base_shape():
    return rippled_base(((37.01,28.13,1.10),(38.20,29.65,1.45),(39.84,30.73,2.29),
       (41.16,31.56,3.85),(41.78,32.08,6.28),(41.88,32.07,8.28),(41.41,31.74,10.82),
       (40.45,30.95,12.24),(39.06,29.85,13.16),(37.64,28.62,13.46)))

def cap_shape():
    # A solid, soft blind cover with a rounded top, not an exposed sharp post.
    return polar(((2.37,ROOF),(CAPR,122.95),(CAPR,114.11),(2.71,113.45),(3.02,MOUTH),
       (4.70,MOUTH),(5.28,113.48),(5.52,114.24),(5.71,116.4),
       (5.61,119.30),(5.28,122.39),(4.66,124.55),(3.81,125.86),(2.67,126.58),
       (1.68,126.93),(.66,127.06)),AX)

def post_shape():
    # Domed top for indexing slips that have already been punched.
    rows=[(1.86,7.21),(2.12,7.52),(PR,9.05),(PR,TIP-PR)]
    for t in np.linspace(.12,1.55,19):
        rows.append((PR*math.cos(t),TIP-PR+PR*math.sin(t)))
    return polar(rows,AX,96)

def ferrule_shape():
    return polar(((4.38,7.66),(4.65,8.0),(4.70,8.43),(4.70,13.16),(5.11,13.34),(5.35,13.53),
        (5.20,13.80),(4.65,14.25),(4.39,14.46),(3.90,14.71),(2.55,14.72),(2.36,14.40),
        (2.340,13.96),(2.340,8.17),(2.49,7.66)),AX)

def indexed(R,ring=False,iswood=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);f=[];uv=[]
    paper=lambda a:(.5+a[0]/85.3,.5+a[1]/71.)
    if not ring:
        f.append(tuple(reversed(range(n))));uv.extend(paper(P[g]) for g in f[-1])
    for i in range(j if ring else j-1):
        h=(i+1)%j
        for k in range(n):
            q=(k+1)%n;f.append((i*n+k,i*n+q,h*n+q,h*n+k))
            uv.extend((paper(P[g]) for g in f[-1]) if iswood else
                      ((i/j,k/n),(i/j,(k+1)/n),((i+1)/j,(k+1)/n),((i+1)/j,k/n)))
    if not ring:
        f.append(tuple((j-1)*n+k for k in range(n)));uv.extend(paper(P[g]) for g in f[-1])
    return P,f,uv

def recalc(me):
    b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(me);b.free();me.update()

def mesh(name,R,mat=None,ring=False,delta=None):
    P,F,U=indexed(R,ring,name==BASE)
    m=bpy.data.meshes.new(name);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source topology "+name)
    if mat:
        m.materials.append(mat);m.uv_layers.new(name="Neri stable UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    if delta is not None:
        o.shape_key_add(name="Basis")
        a=o.shape_key_add(name=KEY)
        a.data.foreach_set("co",((P+np.array(delta))*.001).astype(np.float32).ravel());a.value=0.
    return o

def subtract(o,p,mat):
    t=mesh("Temporary socket void",p)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new("Real blind socket","BOOLEAN");m.solver="EXACT";m.object=t
    bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(t,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for f in o.data.polygons:f.material_index=0
    recalc(o.data)

def assemble(out):
    W=wood(out)
    M=plain(METAL,(.525,.425,.268),.35,.67)
    T=plain(STEEL,(.464,.451,.419),.31,.76)
    S=plain(GUARD,(.327,.386,.187),.61)
    R=plain(RUB,(.070,.061,.055),.79)
    o=mesh(BASE,base_shape(),W)
    subtract(o,polar(((4.42,7.43),(4.76,7.73),(4.77,13.35),(4.96,13.62),(4.96,15.10)),AX,112),W)
    subtract(o,polar(((5.45,DOCK_FLOOR),(5.84,9.33),(5.98,9.71),(6.11,12.87),
                     (6.35,13.56),(6.36,15.32)),DOCK,112),W)
    mesh(POST,post_shape(),T)
    mesh(FERRULE,ferrule_shape(),M,True)
    mesh(CAP,cap_shape(),S,False,LIFT)
    mesh(PAD,rippled_base(((35.45,26.70,0.),(37.30,28.30,.18),(37.80,28.42,.60),
      (37.46,28.11,1.12),(36.22,27.30,1.48))),R)

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main house-building")
    return Path.cwd()/ "assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def inspect(o,mode,name):
    m=[a.material for a in o.material_slots]
    if len(m)!=1 or m[0] is None or m[0].name!=name or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Missing UV or material "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    b=bmesh.new();b.from_mesh(me);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not x.is_manifold for x in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    bad=sum(not x.is_manifold or not x.is_contiguous for x in b.edges)
    tiny=sum(f.calc_area()<1e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or tiny or v<=0:raise ValueError("Invalid reopened mesh "+str((o.name,bad,tiny,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,lim=15.):
    h,_,_,v=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),lim*.001)
    return None if h is None else v*1000.

def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    E={BASE:WOOD,POST:STEEL,FERRULE:METAL,CAP:GUARD,PAD:RUB}
    if set(O)!=set(E):raise ValueError("Named assembly changed")
    D={n:inspect(o,mode,E[n]) for n,o in O.items()}
    b,f,p,c=[D[n][1] for n in (BASE,FERRULE,POST,CAP)]
    if abs(D[PAD][0][:,2].min())>.014 or not b.overlap(D[PAD][1]):raise ValueError("The nonslip foot is not planted")
    if p.overlap(f) or c.overlap(p) or not b.overlap(f) or not b.overlap(p):
        raise ValueError("Rounded post and ferrule are not seated or capped correctly")
    a=ray(c,(*AX,120.10),(0,0,1),8.)
    h=ray(p,(*AX,129),(0,0,-1),12.)
    if a is None or h is None or not .57<a+120.10-(129.-h)<.72:
        raise ValueError("Actual guard roof does not cover the smooth dome")
    g=[];z=[];axes=[]
    for phi in np.linspace(.012,math.tau+.012,28,endpoint=False):
        v=(math.cos(phi),math.sin(phi),0.)
        q=ray(c,(*AX,118.),v,7.);r=ray(p,(*AX,118.),v,7.)
        cf=ray(f,(*AX,11.),v,6.);cr=ray(p,(*AX,11.),v,7.)
        hf=ray(b,(*AX,10.9),v,7.)
        if None in (q,r,cf,cr,hf) or not .227<q-r<.249 or not .108<cf-cr<.125 or not 4.725<hf<4.82:
            raise ValueError("True ferrule, cap or timber bore clearance wrong "+str((q,r,cf,cr,hf)))
        g.append(q-r);z.append(cf-cr);axes.append(hf)
    k=O[CAP].data.shape_keys
    if k is None or k.key_blocks.get(KEY) is None or abs(k.key_blocks[KEY].value)>1e-5:raise ValueError("No parked alternate cap")
    k.key_blocks[KEY].value=1.
    bpy.context.view_layer.update()
    d,t=inspect(O[CAP],mode,GUARD)
    y=ray(b,(*DOCK,19.),(0,0,-1),14.)
    if t.overlap(b) or t.overlap(p) or y is None or not .172<min(d[:,2])-(19.-y)<.208:
        raise ValueError("Parked cap touches the loading seat or floats above its well")
    report=dict(status="passed",format=mode,editable_parts=len(D),rounded_post_top_mm=129.-h,
                post_cap_gaps_mm=[min(g),max(g)],cap_roof_gap_mm=a+120.1-(129.-h),
                ferrule_radial_mm=[min(z),max(z)],timber_socket_radius_mm=[min(axes),max(axes)],
                parked_guard_floor_gap_mm=float(min(d[:,2])-(19.-y)),working_probes=28,
                scope="Geometric desk organization for existing pre-punched slips, not a piercing-force model.")
    with (out/("h420-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(report,fp,indent=2)
    print(json.dumps(report),flush=True)

def receipts(out):
    N=RESOLUTION;t=(np.arange(N,dtype=np.float32)+.5)/N-.5
    x=t[None,:]*67.;y=t[:,None]*96.
    C=(1+.009*np.sin(x*3.1+y*.57)+.008*np.cos(y*2.3-x*.98))[...,None]*np.array([.855,.809,.710],np.float32)
    # Abstract receipt rows, deliberately fictitious and unidentifiable.
    h=np.zeros((N,N),bool)
    for i in range(10):
        j=20.5-i*4.31
        h|=(np.abs(y-j)<(.38 if i else .63))&(((x>-19)&(x<(-2 if i%3 else 4)))|((x>13)&(x<19.5)))
    stripe=(np.abs(y+27.0)<3.20)&(np.abs(x)<18.4)&(np.sin(x*10.1)+.3*np.sin(x*23.)>.36)
    h|=stripe
    C[h]=(.391,.384,.344)
    M=plain("Photo only unidentifiable thermal slip",(.808,.760,.670),.90)
    a=M.node_tree.nodes.new("ShaderNodeTexImage");a.image=save_image("Photo only abstract thermal rows",C,False,output=out,pack=True)
    M.node_tree.links.new(a.outputs["Color"],M.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    theta=np.arange(112)*math.tau/112
    rscale=(abs(np.cos(theta)/27.8)**14+abs(np.sin(theta)/38.)**14)**(-1/14)
    z=(14.89,15.09,15.28,15.47,15.67,15.87)
    for k,zz in enumerate(z):
        F=[]
        a=k*.071-.15
        f=theta+a
        shift=5.0 if k%2 else -7.9
        xy=(rscale*np.cos(f)+AX[0],rscale*np.sin(f)+AX[1]+shift)
        wr=.80+.23*np.sin(theta+k*.6)
        outer=np.c_[xy[0],xy[1],zz+wr*wr]
        inner=np.c_[AX[0]+2.55*np.cos(f),AX[1]+2.55*np.sin(f),np.full(len(f),zz)]
        F=np.asarray([inner,outer,outer+np.array([0.,0.,.129]),inner+np.array([0.,0.,.129])])
        o=mesh("Photo only prepunched mock slip "+str(k),F,M,True)
        U=[(.5+o.data.vertices[l.vertex_index].co.x/.067,
            .5+(o.data.vertices[l.vertex_index].co.y+.008)/.096) for l in o.data.loops]
        o.data.uv_layers[0].data.foreach_set("uv",np.asarray(U,np.float32).ravel())

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.105,-.146,.149),(0.,0.,.059),.170),
       "hero-wide":((.118,-.159,.166),(0.,-.005,.062),.234),
       "detail":((.074,-.114,.113),(.004,0.,.029),.109),
       "use":((-.106,-.160,.149),(-.001,-.005,.053),.165),
       "parked":((.091,-.106,.120),(.009,-.004,.022),.106)}
    p,t,s=V[view];file=out/(mode+"-"+view+"-"+w+".png")
    if file.exists():raise FileExistsError(file)
    sc=load(out,ASSET,mode)
    if view in ("parked","use"):
        o=sc.objects.get(CAP);o.data.shape_keys.key_blocks[KEY].value=1.
    if view=="use":receipts(out)
    cam=studio(sc);cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.001
    g=bpy.data.materials.get("Temporary - matte gray")
    if g:
        backdrop=(.470,.422,.438,1.) if view=="hero-wide" else (.317,.279,.253,1.)
        g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=backdrop
    if view=="hero-wide":
        area=[o for o in sc.objects if o.type=="LIGHT" and o.data.type=="AREA"]
        side=min(area,key=lambda o:o.location.x)
        side.data.color=(1.,.934,.854);side.data.energy*=1.11
        side.data.size*=1.10;side.data.size_y*=1.11
        fill=min(area,key=lambda o:o.location.y)
        fill.data.energy*=1.08
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=outdir(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|hero-wide|detail|use|parked [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
