"""H063 • Reedline original handheld dry carbon-fiber record brush.
Functional references; no replica, removal procedure or static performance claim:
https://www.audioquest.com/products/lp-record-clean-bursh
https://www.project-audio.com/en/product/brush-it/
Two massed fine fibers rows, genuine ferrule apertures, and a rotating protector
with independent pivot pins. Not a wet bath or a needle brush. Record is photo-only.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h038_loam_room_thermostat import skin

ID="H063"
REFS=("https://www.audioquest.com/products/lp-record-clean-bursh","https://www.project-audio.com/en/product/brush-it/")
H=16.97
RI=19.77
RO=21.17
OPENANGLE=math.radians(115.)
FERRULE="True_two_long_slot_independent_brush_ferrule"
FIBER_A="Near_1239_fine_carbon_tufts"
FIBER_B="Far_1239_fine_carbon_tufts"
SHIELD="Movable_quarter_arc_warm_bronze_bristle_protector"
WOOD="Whole_tactile_lifted_walnut_handgrip"
EXPECTED=22

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","closed","detail","hinge","in_use","underside"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep asset in local Studio")
    return a


def xz(x,z,d):return x,d,z
def yz(y,z,d):return d,y,z

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*p) for p in v],f,uv,m,c,(0.,0.))

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return geom(c,n,*blank(rounded(x-w,x+w,y-h,y+h,r),flat(a),flat(b)),m,frame)

def ring_x(c,n,a,b,y,z,ro,ri,m,frame=yz):
    if ri>0.:return geom(c,n,*annulus(y,z,ro,ri,a,b,n=84),m,frame)
    return geom(c,n,*blank(circle(y,z,ro,84),flat(a),flat(b)),m,frame)

def contour(c,n,rows,m):
    v=[]
    for w,h,r,z in rows:
        v.extend((x,y,z) for x,y in rounded(-w,w,-h,h,r))
    k=len(v)//len(rows);f=[];uv=[]
    for j in range(len(rows)-1):
        a=j*k;b=a+k
        for i in range(k):
            q=(i+1)%k;g=(a+i,a+q,b+q,b+i);f.append(g)
            uv.append(tuple((.5+v[x][1]/42.+.008*(v[x][2]-20.),.5+v[x][0]/132.) for x in g))
    q=len(f)
    for face in (tuple(range(k-1,-1,-1)),tuple(range((len(rows)-1)*k,len(rows)*k))):
        f.append(face);uv.append([(.5+v[i][1]/42.,.5+v[i][0]/132.) for i in face])
    o=geom(c,n,v,f,uv,m)
    for p in o.data.polygons:p.use_smooth=p.index<q
    return o

def pose(x,y,z,angle):
    c=math.cos(angle);s=math.sin(angle);z-=H
    return x,c*y-s*z,H+s*y+c*z

def arc_shape(r0,r1,lo,hi,N):
    a=np.linspace(lo,hi,N)
    p=[(r0*math.cos(t),H+r0*math.sin(t)) for t in a]
    p+=[(r1*math.cos(t),H+r1*math.sin(t)) for t in reversed(a)]
    return p

def guard(c,m,angle=OPENANGLE):
    metal,olive,steel,carbon,seal,wood=m
    tilt=lambda u,v,w:pose(w,u,v,angle)
    a,b=map(math.radians,(188.,352.))
    p=arc_shape(RI,RO,a,b,57)
    geom(c,SHIELD,*blank(p,flat(-60.35),flat(60.35)),metal,tilt)
    p=arc_shape(RO-.17,RO+.61,math.radians(244.),math.radians(294.),24)
    geom(c,"Movable_soft_warm_grip_strip_on_outside_of_swing_cover",*blank(p,flat(-42.8),flat(42.8)),wood,tilt)
    for s,n in ((-1.,"L"),(1.,"R")):
        aa,bb=sorted((s*59.72,s*63.23))
        p=arc_shape(RI-.76,RO-.1,a+.05,b-.05,52)
        geom(c,n+"_movable_guard_end_mounting_rim",*blank(p,flat(aa),flat(bb)),metal,tilt)
        # Distinct side boss carries a genuine center pin hole; peripheral arch
        # web links the rotational support to the actual protective cover.
        aa,bb=sorted((s*61.02,s*63.17))
        p=arc_shape(5.01,RI+1.12,math.radians(237.),math.radians(303.),26)
        geom(c,n+"_movable_radial_guard_web",*blank(p,flat(aa),flat(bb)),olive,tilt)
        aa,bb=sorted((s*61.03,s*63.8))
        ring_x(c,n+"_movable_true_guard_axial_bush",aa,bb,0.,H,7.12,3.45,metal,tilt)

def tufts(c,n,sign,m):
    N=6;v=[];f=[];uv=[]
    for j in range(7):
        for i in range(177):
            x=-54.01+i*.611+.065*math.sin(i*.79+j*2.31)
            y=sign*(3.05+j*.501+.054*math.sin(i*.664+j*.42))
            r=.075+.017*math.cos(i*.496+j*1.93)
            bend=.112*math.cos(i*.429+j*.76)
            low=.063+.084*(.5+.5*math.sin(i*.513+j*.26))
            rows=((13.67,r,.0,0.),(11.41,r*1.10,.015,.012),
                  (5.12,r*.78,bend*.41,.048),(low,r*.48,bend,.062))
            k=len(v)
            for z,r0,dx,dy in rows:
                for k0 in range(N):
                    a=k0*math.tau/N
                    v.append((x+dx+r0*math.cos(a),y+sign*dy+r0*math.sin(a),z))
            for r0 in range(len(rows)-1):
                a=r0*N+k;b=a+N
                for u in range(N):
                    q=(u+1)%N
                    f.append((a+u,a+q,b+q,b+u))
                    uv.append(((u/N,r0/4),((u+1)/N,r0/4),((u+1)/N,(r0+1)/4),(u/N,(r0+1)/4)))
            for face in (tuple(range(k+N-1,k-1,-1)),tuple(range(k+3*N,k+4*N))):
                f.append(face);uv.append([(.5+(v[q][0]-x)/2.,.5+(v[q][1]-y)/2.) for q in face])
    o=geom(c,n,v,f,uv,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4

def body(c,m):
    metal,olive,steel,carbon,seal,wood=m
    # Generate the two long windows in normalized aspect before restoring the
    # long axis; uniform-angle sampling in mm truncates slender slot outlines.
    scale=18.
    holes=((-4.55,0.,1.8,54.7/scale,.18),(4.55,0.,1.8,54.7/scale,.18))
    geom(c,FERRULE,*skin((-10.2,0.,10.2),holes,12.37,15.01,(-58.41/scale,58.411/scale),steps=25),
         steel,lambda y,x,z:(x*scale,y,z))
    contour(c,"Satin_warm_olive_structural_aluminum_spine",
            ((58.25,9.3,7.98,14.88),(59.22,9.83,8.39,15.52),(59.74,10.15,8.55,16.5),
             (60.02,10.01,8.27,19.21),(59.72,9.31,8.02,20.89),(57.86,8.48,7.05,22.12)),olive)
    contour(c,WOOD,((57.83,8.35,7.02,21.58),(58.72,8.49,7.1,22.58),(58.29,8.35,7.11,24.11),
                    (57.53,7.71,6.71,26.02),(55.12,6.46,5.82,27.17),(50.01,5.66,4.88,27.48)),wood)
    rr(c,"Small_bronze_maker_line_inlaid_atom",0.,0.,12.72,.393,.287,27.42,27.625,metal)
    for s,n in ((-1.,"L"),(1.,"R")):
        a,b=sorted((s*54.85,s*60.94))
        rr(c,n+"_independent_plug_axle_anchor",0.,H,9.11,7.72,4.21,a,b,seal,yz)
        a,b=sorted((s*59.13,s*65.33))
        ring_x(c,n+"_independent_full_through_pivot_pin",a,b,0.,H,3.39,0.,steel)
        a,b=sorted((s*63.84,s*66.31))
        ring_x(c,n+"_independent_retaining_pin_end",a,b,0.,H,4.39,0.,metal)
    for s,n,ff in ((-1.,"Near",FIBER_A),(1.,"Far",FIBER_B)):
        rr(c,n+"_separate_fine_fiber_retaining_insert",0.,s*4.55,54.81,1.7,1.42,13.39,16.41,seal)
        tufts(c,ff,s,carbon)

def wood_map(n=1024):
    rng=np.random.default_rng(633952)
    q=np.arange(n,dtype=np.float32)/n;u=q[None,:];v=q[:,None];a=lattice(rng,35,n);b=lattice(rng,152,n)
    x=u+.033*np.sin(v*math.tau+.17)+.007*np.sin(3.*v*math.tau+.77)+.0027*a
    rings=(.5+.5*np.sin(math.tau*(51.*x+.42*np.sin(6.*math.tau*x))))**4
    fibers=(.5+.5*np.sin(math.tau*(158.*x+.54*np.sin(4.*math.tau*x))))**9
    base=(1.+.058*a+.05*rings-.113*fibers+.012*b)[...,None]*np.array((.672,.457,.306),dtype=np.float32)
    relief=.065*rings-.091*fibers+.045*b
    dx=.166*(np.roll(relief,-1,axis=1)-np.roll(relief,1,axis=1))
    dy=.166*(np.roll(relief,-1,axis=0)-np.roll(relief,1,axis=0))
    z=np.sqrt(1.+dx*dx+dy*dy)
    return base,np.stack((.5-.5*dx/z,.5+.5*dy/z,.5+.5/z),axis=-1)

def materials(out):
    metal=mat("H063 satin copper warm protective guard",.419,(.354,.212,.134),.72)[0]
    olive=mat("H063 smoothed olive inert structural ferrule",.499,(.163,.191,.127),.55)[0]
    steel=mat("H063 warm-silver micro pin and ferrule hardware",.45,(.389,.363,.287),.65)[0]
    carbon=mat("H063 soft-sheen individual black carbon-like fibers",.566,(.055,.063,.057),.14)[0]
    seal=mat("H063 felted tone neutral resin end anchor",.635,(.099,.091,.067))[0]
    wood,b=mat("H063 amber quarter-cut walnut handgrip",.5,(.374,.199,.101))
    nt=wood.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h063wood_",dir=out) as d:
        for key,rgb in zip(("BaseColor","Normal"),wood_map()):
            p=Path(d)/("H063_walnut_"+key+".png");png(p,rgb)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H063 warm walnut "+key
            if key=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im;maps.append(t)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap"
    nt.links.new(maps[1].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs["Normal"],b.inputs["Normal"])
    return metal,olive,steel,carbon,seal,wood

def product(c,m):
    body(collection("01 • Dry twin rows and continuous walnut core",c),m)
    guard(collection("02 • Genuinely pivoting protective guard only",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H063 Reedline • individual handheld dry carbon record brush",sc.collection)
    c["references"]=list(REFS);c["scope"]="Two actual fine tuft curtains, inert stylized carbon material, physical rotating exterior protector. No electrical or cleaning guarantee."
    product(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=65.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None


def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} parts; no photography props allowed")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            pmin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or vol<=0. or not o.data.uv_layers or pmin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={pmin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n==FERRULE and e!=-2:raise ValueError("both true carbon row openings required")
            if n in {FIBER_A,FIBER_B} and e!=2478:raise ValueError("1239 separate closed tufts in each row required")
            if n.endswith("guard_axial_bush") and e!=0:raise ValueError("true pivot opening demanded")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for s,n,fn in ((-1.,"L",FIBER_A),(1.,"R",FIBER_B)):
        p=cast(obs[n+"_independent_full_through_pivot_pin"],(s*70.,.12,H+.18),(-s,0.,0.),18.)
        if p is None:raise ValueError("true full pin")
        if cast(obs[n+"_movable_true_guard_axial_bush"],(s*70.,.12,H+.18),(-s,0.,0.),18.) is not None:
            raise ValueError("pivot sleeve requires unblocked hole")
        for x in (-48.5,-20.4,.2,24.11,48.9):
            if cast(obs[FERRULE],(x,4.55*s,8.8),(0.,0.,1.),12.) is not None:
                raise ValueError("real open brush row slots required")
        qs=[o.matrix_world@v.co for o in (obs[fn],) for v in o.data.vertices]
        vals=[v.z*1000. for v in qs]
        if not .054<min(vals)<.075 or max(vals)<13.5:raise ValueError("true fine-carbon section height")
        r=max(math.hypot(pp.y*1000.,pp.z*1000.-H) for pp in qs)
        if RI-r<1.5:raise ValueError("insufficient real-sweep clearance between fibers and the protector")
    r1=min(math.hypot((obs[SHIELD].matrix_world@v.co).y*1000.,
                           (obs[SHIELD].matrix_world@v.co).z*1000.-H) for v in obs[SHIELD].data.vertices)
    close(r1,RI,.049,"actual protective circular envelope")
    wg=min(abs((o.matrix_world@v.co).x*1000.) for n,o in obs.items()
           if n.endswith("movable_radial_guard_web") for v in o.data.vertices)
    en=max(abs((o.matrix_world@v.co).x*1000.) for n,o in obs.items()
           if n.endswith("independent_plug_axle_anchor") for v in o.data.vertices)
    if wg<=en+.045:raise ValueError("actual end webs must rotate freely off the fixed axle anchors")
    return {"format":label,"passed":True,"parts":rows,"closed_fine_fibers_total":2478,
            "pivoting_protection_faces_clear_of_bristles":True,
            "actual_axial_guide_spacing_mm":round(wg-en,4),"photo_only_vinyl":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        packed=[i.name for i in bpy.data.images if i.name.startswith("H063 warm walnut ") and i.packed_file]
        if len(packed)!=2:raise ValueError("two packed warm veneer maps")
        d["packed_maps"]=sorted(packed)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        m=[m for m in q.get("materials",[]) if m.get("name","").startswith("H063 amber quarter-cut")]
        if len(q.get("meshes",[]))!=EXPECTED or len(m)!=1:raise ValueError("GLB actual component invariants")
        if "baseColorTexture" not in m[0].get("pbrMetallicRoughness",{}) or "normalTexture" not in m[0]:
            raise ValueError("GLB wood color and normal maps")
        if len(q.get("images",[]))<2 or any("bufferView" not in im for im in q["images"]):
            raise ValueError("GLB all rasters embedded")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV missing from GLB")
        d["glb_editable_carbon_bristles_and_guard"]=True
    print("H063 QA "+json.dumps(d),flush=True)

def witness(c):
    vinyl,_=mat("Photo only deep slate unpowered media surface",.37,(.064,.068,.062),.10)
    badge,_=mat("Photo only mute earth and salmon blank label",.788,(.305,.174,.113))
    rim,_=mat("Photo only subtle press witness rings—not audio",.423,(.081,.085,.075),.14)
    p=(-64.,-48.)
    def add(n,a,b,m,r=150.81,ri=3.63):
        geom(c,n,*annulus(*p,r,ri,a,b,n=144),m)
    add("Photo only generic practice record surface",-2.29,-.065,vinyl)
    add("Photo only center blank muted clay paper label",-.063,.024,badge,r=46.,ri=3.68)
    for i in range(8):
        q=57.22+i*9.35
        add("Photo only vinyl witness etched reflection line "+str(i),-.07,-.010,rim,r=q+.48,ri=q)

def stage(sc,view):
    c=collection("Photo only • listening room tabletop scale cue",sc.collection)
    desk,_=mat("Photo only dark cool-neutral matte listening surface",.802,(.136,.152,.141))
    wall,_=mat("Photo only muted mineral blue-gray wall",.822,(.098,.146,.159))
    coat_rect(c,"Photo only dark smoked birch tabletop",-426.,426.,-396.,377.,-22.,(-2.4 if view=="in_use" else -.14),
               desk,r=8.7,ed=0.)
    coat_rect(c,"Photo only blue-shale wall",-442.,442.,-285.,-269.,-38.,337.,wall,r=7.8,ed=0.)
    if view=="in_use":witness(c)

def all_pose(sc,mat):
    for o in sc.objects:
        if o.type=="MESH":o.matrix_world=mat@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="closed":
        pivot=Vector((0.,0.,H*.001))
        m=Matrix.Translation(pivot)@Matrix.Rotation(-OPENANGLE,4,"X")@Matrix.Translation(-pivot)
        for o in sc.objects:
            if o.name==SHIELD or "movable" in o.name.lower():o.matrix_world=m@o.matrix_world
        low=min((o.matrix_world@p.co).z for o in sc.objects if o.type=="MESH" for p in o.data.vertices)
        all_pose(sc,Matrix.Translation(Vector((0.,0.,.0002-low))))
    if a.view=="underside":
        m=Matrix.Rotation(math.radians(-156.),4,"X")
        low=min((m@o.matrix_world@p.co).z for o in sc.objects if o.type=="MESH" for p in o.data.vertices)
        all_pose(sc,Matrix.Translation(Vector((0.,0.,.0002-low)))@m)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=7
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.81 if a.view!="in_use" else .89))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.11
    sc.world=bpy.data.worlds.new("Photo only • dim blue-green quiet studio");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.451,.548,.593,1.)
    bg.inputs["Strength"].default_value=.34
    for label,p,w,ws,hs,col,look in (
       ("Soft warm bronze strip",(-.101,.106,.13),3.17,.048,.103,(1.,.864,.735),(0.,.01,.024)),
       ("Cool bristle grazing directional lift",(.097,.098,.066),1.56,.032,.094,(.813,.929,1.),(.022,.0,.013)),
       ("Faint wood and curved canopy back rim",(-.068,-.127,.111),2.98,.07,.111,(1.,.915,.802),(.0,-.005,.015)),
       ("Grazing gap light",(.067,.049,.211),1.88,.113,.078,(.942,.938,.876),(.0,.004,.019))):
       bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
       o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="closed":pos,look,zoom=(.063,.131,.089),(.0,0.,.022),.156
    elif a.view=="hinge":pos,look,zoom=(.128,.077,.079),(.055,.005,.018),.081
    elif a.view=="in_use":pos,look,zoom=(.062,.20,.148),(-.021,-.018,.011),.205
    elif a.view=="underside":pos,look,zoom=(.062,.109,.111),(0.,.002,.027),.153
    elif a.view=="detail":pos,look,zoom=(.051,.123,.044),(.008,.002,.013),.116
    else:pos,look,zoom=(.062,.141,.088),(.0,.003,.018),.161
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
