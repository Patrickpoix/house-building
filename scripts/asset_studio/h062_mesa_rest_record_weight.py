"""H062 • Mesa Rest original standalone center-of-record gravity puck.
Functional precedents only, not copies or loading/audio recommendations:
https://www.project-audio.com/en/product/record-puck-e/
https://www.audio-technica.co.jp/product/AT618a
A record-interfacing blind spindle socket and true broad protected pad are modeled.
It is a visual asset, not a certified load, performance claim or compatibility guide.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle

ID="H062"
REFS=("https://www.project-audio.com/en/product/record-puck-e/","https://www.audio-technica.co.jp/product/AT618a")
CORE="One_blind_bored_turned_gravity_weight_alloy_body"
FELT="Independent_annular_record_label_protection_felt"
LINER="Independent_black_polymer_spindle_guide_sleeve"
WOOD="Fluted_quarter_sawn_walnut_upper_grip_graduated_profile"
TRIM="Independent_warm_copper_crown_separator"
EXPECTED=6
RP=39.1
CENTER=3.735
CORE_M=((2.91,20.33),(13.98,20.33),(25.37,20.33),(27.67,20.49),(29.66,19.74),
       (31.58,17.54),(32.67,14.98),(33.14,11.84),(34.91,9.8),(37.12,8.86),(38.47,7.67),
       (39.1,6.01),(39.1,4.06),(38.33,2.49),(37.46,1.76),(35.88,1.35),(33.41,1.35),
       (32.94,1.63),(8.12,1.63),(5.86,1.57),(5.47,1.94),(5.41,4.11),(5.27,4.47),
       (5.27,12.41),(5.15,13.85),(4.62,14.67),(3.87,14.92),(1.82,14.92))
W_GRIP=((5.2,19.78),(18.63,19.78),(25.63,19.78),(27.51,19.92),
       (28.53,20.48),(29.26,21.78),(29.35,23.63),(28.83,25.33),(27.6,26.63),(24.54,27.39),
       (17.34,27.72),(10.5,27.82),(4.18,27.88))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","bore","detail","in_use","exploded"),default="hero")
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


def axial(c,n,p,m,loop=False,seg=144,knurl=None,xy=(0.,0.),wood=False):
    if knurl is None:knurl={}
    v=[];f=[];uv=[]
    for j,(r,z) in enumerate(p):
        for i in range(seg):
            t=i*math.tau/seg
            r1=r+knurl.get(j,0.)*(.57+.43*math.cos(12.*t+.31))
            v.append((xy[0]+r1*math.cos(t),xy[1]+r1*math.sin(t),z))
    for j in range(len(p) if loop else len(p)-1):
        a=j*seg;b=(j+1)%len(p)*seg
        for i in range(seg):
            q=(i+1)%seg;face=(a+i,a+q,b+q,b+i);f.append(face)
            if wood:uv.append(tuple((.5+(v[k][0]-xy[0])/76.,.5+(v[k][1]-xy[1])/76.+(v[k][2]-20.)*.014) for k in face))
            else:uv.append(((i/seg,j/len(p)),((i+1)/seg,j/len(p)),((i+1)/seg,(j+1)/len(p)),(i/seg,(j+1)/len(p))))
    tess=len(f)
    if not loop:
        for q in (tuple(range(seg-1,-1,-1)),tuple(range((len(p)-1)*seg,len(p)*seg))):
            f.append(q);uv.append([(.5+(v[i][0]-xy[0])/76.,.5+(v[i][1]-xy[1])/76.) for i in q])
    o=solid(n,v,f,uv,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=p.index<tess
    return o

def pbr(n=1024):
    rng=np.random.default_rng(625553)
    phase=np.arange(n,dtype=np.float32)/n;u=phase[None,:];v=phase[:,None]
    a=lattice(rng,40,n);b=lattice(rng,176,n);f=lattice(rng,296,n)
    cu=u+.046*np.sin(v*math.tau+.4)+.010*np.sin(v*math.tau*3.+1.3)+.0013*a
    slow=(.5+.5*np.sin(math.tau*(37.*cu+.44*np.sin(4.*math.tau*cu))))**3
    thin=(.5+.5*np.sin(math.tau*(164.*cu+.37*np.sin(7.*math.tau*cu))))**9
    deep=np.clip(.62-.82*thin-.19*b,-.8,.87)
    tone=1.+.066*a+.029*slow-.142*thin+.017*b
    wood=np.asarray((.667,.461,.299),dtype=np.float32)*tone[...,None]
    felt=(.765,.777,.684)
    carpet=(1.+.045*a+.056*b+.049*f)[...,None]*np.asarray(felt,dtype=np.float32)*.52
    def dr(relief,power):
        dx=power*(np.roll(relief,-1,axis=1)-np.roll(relief,1,axis=1))
        dy=power*(np.roll(relief,-1,axis=0)-np.roll(relief,1,axis=0))
        z=np.sqrt(1.+dx**2+dy**2)
        return np.stack((.5-.5*dx/z,.5+.5*dy/z,.5+.5/z),axis=-1)
    return (wood,dr(.08*slow-.08*thin+.032*b,.16)),(carpet,dr(.08*a+.075*b+.06*f,.19))

def materials(out):
    core=mat("H062 bronze olive anodized turned metal weight",.462,(.286,.217,.139),.69)[0]
    liner=mat("H062 matte green-black registration polymer",.682,(.069,.082,.065))[0]
    trim=mat("H062 satin light-burnished champagne copper trim",.412,(.411,.268,.151),.71)[0]
    mark=mat("H062 small low-sheen bronze maker mark",.47,(.466,.306,.169),.67)[0]
    fill=[];w,f=pbr()
    with tempfile.TemporaryDirectory(prefix="_h062materials_",dir=out) as td:
        for key,r,col,pixels in (("walnut",.525,(.321,.176,.087),w),
                                  ("felt",.84,(.137,.143,.112),f)):
            m,b=mat("H062 pressed "+key,r,col)
            nt=m.node_tree;unique=[]
            for chan,arr in zip(("BaseColor","Normal"),pixels):
                p=Path(td)/("H062_"+key+"_"+chan+".png");png(p,arr)
                im=bpy.data.images.load(str(p),check_existing=False);im.name="H062 "+key+" "+chan
                if chan=="Normal":im.colorspace_settings.name="Non-Color"
                im.pack();im.filepath="//"+p.name
                t=nt.nodes.new("ShaderNodeTexImage");t.image=im;unique.append(t)
            nt.links.new(unique[0].outputs["Color"],b.inputs["Base Color"])
            nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap"
            nt.links.new(unique[1].outputs["Color"],nn.inputs["Color"])
            nt.links.new(nn.outputs["Normal"],b.inputs["Normal"]);fill.append(m)
    return core,liner,trim,mark,*fill

def product(c,m):
    alloy,poly,trim,brand,wood,felt=m
    base=collection("01 • True gravity body and concentric blind spindle socket",c)
    axial(base,CORE,CORE_M,alloy)
    axial(base,LINER,((CENTER,2.35),(CENTER,11.83),(3.91,12.12),(4.96,12.26),
          (5.16,11.89),(5.19,4.59),(5.04,4.19),(4.89,2.33),(4.67,2.04),(3.98,2.04)),
          poly,True,seg=128)
    axial(base,FELT,((7.68,.19),(7.98,.015),(32.87,.015),(33.01,.16),(33.01,1.21),(32.86,1.67),
          (7.97,1.67),(7.66,1.39)),felt,True,seg=160)
    above=collection("02 • Independently editable walnut grip and champagne trim",c)
    axial(above,TRIM,((26.81,18.09),(30.18,18.09),(30.5,18.44),(30.93,19.47),
          (30.82,20.09),(30.02,20.78),(29.35,21.0),(28.28,21.0),(27.17,20.4)),trim,True,seg=132)
    axial(above,WOOD,W_GRIP,wood,seg=144,knurl={3:.09,4:.21,5:.44,6:.51,7:.26},wood=True)
    path=[(-4.6,-1.1),(-2.96,.8),(-1.61,-.15),(0.,1.92),(1.61,-.15),(2.96,.8),(4.6,-1.1),
          (4.04,-1.29),(2.86,.23),(1.57,-.72),(0.,1.34),(-1.57,-.72),(-2.86,.23),(-4.04,-1.29)]
    solid("Subtle_mountain_line_small_inset_mark",*blank(path,flat(27.832),flat(27.943)),brand,above,(0.,0.))

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H062 Mesa Rest • standalone gravity record stabilizer",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original playable-media accessory model only, no provided record, load rating or sound claim."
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
        raise ValueError(f"{len(obs)} vs {EXPECTED} components; record is photo-only")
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
            if n in {FELT,LINER,TRIM} and e!=0:raise ValueError(n+": genuine central opening")
            if n==CORE and e!=2:raise ValueError("weight is a closed cavity and roof, not a through ring")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    p=cast(obs[CORE],(.34,.29,-3.),(0.,0.,1.),25.)
    if p is None:raise ValueError("actual axis recess must close inside metal body")
    close(p[2],14.92,.04,"actual center blind spindle pocket depth")
    p=cast(obs[CORE],(.34,.29,25.),(0.,0.,-1.),18.)
    if p is None:raise ValueError("separate top face of metal weight must exist")
    close(p[2],20.33,.045,"actual pocket has solid metal above it")
    if cast(obs[LINER],(.33,.28,-3.),(0.,0.,1.),17.) is not None:
        raise ValueError("polymer sleeve should leave real spindle opening")
    radial=cast(obs[LINER],(0.,.23,8.32),(1.,0.,0.),9.)
    if radial is None:raise ValueError("spindle radial locating surface missing")
    dimension=math.hypot(radial[0],radial[1])
    close(dimension,CENTER,.027,"actual locating sleeve inside radius")
    z=[]
    for r in (10.4,19.7,31.0):
        for j in range(8):
            a=(j+.062)*math.tau/8.
            x=r*math.cos(a);y=r*math.sin(a)
            p=cast(obs[FELT],(x,y,-2.),(0.,0.,1.),8.)
            if p is None:raise ValueError("annular felt actual contact missing")
            close(p[2],.015,.033,"actual broad contact face stays coplanar")
            z.append(p[2])
    fdiam=2.*1000.*max(math.hypot((obs[FELT].matrix_world@i.co).x,(obs[FELT].matrix_world@i.co).y)
                     for i in obs[FELT].data.vertices)
    close(fdiam,66.02,.045,"actual record-label contact pad perimeter")
    return {"format":label,"passed":True,"parts":rows,"blind_spindle_socket_depth_mm":14.92,
            "actual_locating_bore_diameter_mm":round(2.*dimension,4),
            "actual_felt_contact_diameter_mm":round(fdiam,4),"felt_plane_waviness_mm":round(max(z)-min(z),5),
            "standalone_center_pressure_accessory":True,"not_a_weight_rating":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        packed=[i.name for i in bpy.data.images if i.name.startswith(("H062 walnut ","H062 felt ")) and i.packed_file]
        if len(packed)!=4:raise ValueError("two packed maps on both walnut and felt")
        d["packed_walnut_and_felt_maps"]=sorted(packed)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        texture=[m for m in mats if m.get("name","").startswith(("H062 pressed walnut","H062 pressed felt"))]
        if len(q.get("meshes",[]))!=EXPECTED or len(texture)!=2:raise ValueError("GLB missing components or outer materials")
        if any("baseColorTexture" not in m.get("pbrMetallicRoughness",{}) or "normalTexture" not in m for m in texture):
            raise ValueError("both physically distinct textures require UV color and tangent normal")
        if len(q.get("images",[]))<4 or any("bufferView" not in im for im in q["images"]):
            raise ValueError("all four texture rasters must be embedded")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV not present")
        d["glb_independent_walnut_felt_and_blind_recess"]=True
    print("H062 QA "+json.dumps(d),flush=True)

def record(c):
    # Illustration only: neither the large record nor its spindle is delivered.
    vinyl,_=mat("Photo only deep smoke visual record",.324,(.065,.061,.054),.12)
    print0,_=mat("Photo only salmon clay blank record labeling",.788,(.331,.181,.119))
    micro,_=mat("Photo only subtle smoked highlights over record track",.389,(.079,.073,.059),.14)
    metal,_=mat("Photo only satin spindle shaft centered",.421,(.391,.392,.359),.71)
    axial(c,"Photo only generic spindle demonstration record",
          ((3.67,-2.),(148.39,-2.),(150.59,-1.71),(150.81,-1.06),(150.3,-.60),
           (48.37,-.63),(3.67,-.63)),vinyl,True,seg=180)
    axial(c,"Photo only small drawn label under felt",
          ((3.69,-.64),(47.46,-.64),(47.66,-.40),(47.63,.01),(3.69,.01)),print0,True,seg=180)
    for i in range(12):
        r=72.31+i*5.842
        axial(c,"Photo only tiny non-audio edge highlight "+str(i),
              ((r-.3,-.64),(r+.06,-.64),(r+.13,-.52),(r-.26,-.52)),micro,True,seg=168)
    axial(c,"Photo only representative actual round reference spindle",
          ((2.45,-2.24),(3.52,-2.13),(3.55,10.3),(3.43,11.23),(2.56,12.5),(1.74,12.61)),
          metal,seg=112)

def stage(sc,view):
    c=collection("Photo only • dark slate and listening room context",sc.collection)
    shade,_=mat("Photo only moody desaturated graphite floor",.798,(.136,.151,.137))
    wall,_=mat("Photo only smoked blue-sage background",.822,(.093,.135,.150))
    coat_rect(c,"Photo only mineral tabletop",-479.,479.,-396.,397.,-20.,(-2.3 if view=="in_use" else -.12),
              shade,r=6.6,ed=0.)
    coat_rect(c,"Photo only low mineral wall",-430.,430.,-233.,-219.,-20.,381.,wall,r=8.1,ed=0.)
    if view=="in_use":record(c)

def setup_exploded(sc):
    for o in sc.objects:
        if o.name in {WOOD,TRIM,"Subtle_mountain_line_small_inset_mark"}:
            d=.022 if o.name==TRIM else .041
            o.matrix_world=Matrix.Translation(Vector((0.,0.,d)))@o.matrix_world

def setup_bore(sc):
    objects=[o for o in sc.objects if o.type=="MESH"]
    mx=Matrix.Rotation(math.radians(166.),4,"X")
    low=min((mx@o.matrix_world@v.co).z for o in objects for v in o.data.vertices)
    mx=Matrix.Translation(Vector((0.,0.,.00031-low)))@mx
    for o in objects:o.matrix_world=mx@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="exploded":setup_exploded(sc)
    if a.view=="bore":setup_bore(sc)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=7
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.94 if a.view=="exploded" else .82))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.12
    sc.world=bpy.data.worlds.new("Photo only • blue-gray mellow room");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.443,.533,.588,1.)
    bg.inputs["Strength"].default_value=.36
    for label,p,w,ws,hs,col,look in (
        ("Tall warm copper key",(-.098,.131,.146),4.75,.057,.125,(1.,.873,.748),(0.,.004,.018)),
        ("Slender cool kick into machining",(.127,.044,.101),2.91,.045,.112,(.832,.924,1.),(.0,.003,.015)),
        ("Satin wood shaped soft upper wash",(-.011,-.099,.209),4.15,.074,.105,(1.,.911,.798),(0.,0.,.023)),
        ("Pale felt visibility fill",(.018,.121,.162),1.51,.095,.097,(.912,.947,1.),(0.,.0,.029))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="bore":pos,look,zoom=(.051,.055,.206),(0.,.001,.027),.102
    elif a.view=="exploded":pos,look,zoom=(.094,.175,.138),(0.,0.,.035),.137
    elif a.view=="detail":pos,look,zoom=(.082,.088,.096),(.011,.002,.021),.081
    elif a.view=="in_use":pos,look,zoom=(.102,.173,.187),(.0,.003,.009),.235
    else:pos,look,zoom=(.086,.151,.104),(.0,.0,.013),.117
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
