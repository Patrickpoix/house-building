"""H039 • Ember Veil, original freestanding arched fireplace mesh screen.
Function references: Pilgrim Arch and Rejuvenation flat guard, not a replica.
https://www.pilgrimhearth.com/product/arch/
https://www.rejuvenation.com/products/forged-iron-spark-guard/
No heat rating, ember rating, stability, child protection or fire safety claim.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle
from h009_city_stroller import pipe

ID="H039"
REFS=("https://www.pilgrimhearth.com/product/arch/",
      "https://www.rejuvenation.com/products/forged-iron-spark-guard/")
PITCH=5.55
MESH_W=437.6
MESH_SH=607.9
MESH_RISE=93.1
MESH_BOTTOM=39.0
X0=0.0
Z0=42.4
WR=.47
AMP=.481
SIDES=6
BATCH=16
FIXED=27

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","mesh","foot","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file() or not (p/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=p/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=p/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("asset must stay under local Studio")
    return a

def piece(c,n,data,m,pose=lambda x,y,z:(x,y,z)):
    v,f,u=data
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def plate(c,n,p,a,b,m):
    return piece(c,n,blank(p,flat(a),flat(b)),m,lambda x,z,y:(x,y,z))

def outline(w,b,sh,rise,r):
    out=[]
    for t in range(13):
        a=math.radians(-90.+90.*t/12.)
        out.append((w-r+r*math.cos(a),b+r+r*math.sin(a)))
    for t in range(111):
        a=math.pi*t/110.
        out.append((w*math.cos(a),sh+rise*math.sin(a)))
    for t in range(13):
        a=math.radians(180.+90.*t/12.)
        out.append((-w+r+r*math.cos(a),b+r+r*math.sin(a)))
    return out

def ring(c,n,rows,m):
    v=[(x,y,z) for w,b,sh,rise,r,y in rows for x,z in outline(w,b,sh,rise,r)]
    k=len(v)//len(rows);f=[]
    for j in range(len(rows)):
        a=j*k;b=((j+1)%len(rows))*k
        for i in range(k):
            q=(i+1)%k;f.append((a+i,a+q,b+q,b+i))
    u=[[(.5+v[i][0]/934.,v[i][2]/735.) for i in p] for p in f]
    o=piece(c,n,(v,f,u),m)
    for p in o.data.polygons:p.use_smooth=True
    return o

def border(c,ms):
    body,rim,wire,base,pad=ms
    ring(c,"Rounded_solid_stock_arch_outer_frame",
         ((448.,12.,612.,102.,15.5,-10.1),(453.8,8.1,616.,105.5,18.3,-7.55),
          (455.5,6.95,617.6,107.2,18.9,-4.55),(455.5,6.95,617.6,107.2,18.9,5.34),
          (453.3,8.47,616.,105.1,17.4,8.47),(451.,10.22,614.8,103.4,15.85,9.35),
          (441.0,31.6,611.5,95.55,10.5,9.35),(438.4,34.2,611.0,94.29,9.1,7.76),
          (437.45,36.9,610.8,93.5,9.,4.7),(437.45,36.9,610.8,93.5,9.,-5.4),
          (441.25,32.35,611.25,95.8,10.4,-9.2),(445.2,28.1,611.7,98.7,11.8,-10.1)),body)
    ring(c,"Burnished_inset_retaining_bead",
         ((441.25,33.1,610.8,95.2,10.2,3.93),(442.01,32.3,611.1,95.75,10.62,7.82),
          (439.6,34.91,610.7,94.42,9.46,9.71),(432.45,43.2,608.25,89.5,8.02,9.74),
          (430.7,45.1,607.1,87.9,7.1,7.27),(430.7,45.1,607.1,87.9,7.1,3.95)),rim)
    ring(c,"Dark_back_wire_capture_strip",
         ((442.5,31.2,612.0,95.7,10.2,-4.62),(443.1,31.,612.02,96.2,10.45,-1.4),
          (429.65,46.4,607.6,88.,7.35,-1.18),(429.65,46.4,607.6,88.,7.35,-4.62)),base)
    p=rounded(-441.1,441.1,13.44,57.1,15.9)
    plate(c,"Low_independent_rolled_hearth_kick_apron",p,1.45,12.34,body)
    plate(c,"Subtle_burnished_hem_across_low_apron",rounded(-418.,418.,46.9,50.1,1.28),12.2,13.02,rim)

def handle(c,ms):
    body,rim,wire,base,pad=ms
    for s,label in ((-1.,"L"),(1.,"R")):
        x=s*445.55
        for tag,z in (("lower",480.),("upper",547.9)):
            plate(c,label+"_"+tag+"_pull_collar",rounded(x-7.,x+7.,z-11.,z+11.,5.45),7.69,12.36,body)
            q=annulus(x,z,4.8,2.63,11.63,15.72,48)
            piece(c,label+"_"+tag+"_press_fit_pull_bezel",q,rim,lambda x,z,y:(x,y,z))
        ps=[(x,11.3,480.),(x+s*2.4,20.1,480.7),(x+s*6.3,34.4,486.5),
            (x+s*7.41,40.8,498.0),(x+s*7.41,40.8,529.85),(x+s*6.3,34.4,541.4),
            (x+s*2.4,20.1,547.2),(x,11.3,547.9)]
        pipe(c,label+"_open_curved_pickup_handle",ps,3.98,rim,True)

def foot(c,ms):
    body,rim,wire,base,pad=ms
    for s,tag in ((-1.,"L"),(1.,"R")):
        x=s*332.
        rows=((-117.,12.8,4.7,11.9),(-111.8,15.53,4.25,14.1),(-94.,18.15,4.38,16.83),
              (-70.,18.7,6.65,20.42),(-43.,19.1,9.24,31.1),(-23.3,19.1,12.1,42.71),
              (-11.,19.35,12.9,50.8),(11.,19.35,12.9,50.8),(30.,18.95,10.4,42.3),
              (55.,18.7,7.28,28.7),(88.,18.3,5.1,17.95),(115.7,16.13,4.28,14.8),
              (132.4,14.6,4.62,12.42),(136.2,11.48,4.99,12.21))
        sec=[[(u,y,z) for u,z in rounded(x-w,x+w,b,t,min(2.65,(t-b)*.32))] for y,w,b,t in rows]
        k=len(sec[0]);v=[p for row in sec for p in row]
        f=[tuple(range(k-1,-1,-1)),tuple(range((len(sec)-1)*k,len(sec)*k))]
        for j in range(len(sec)-1):
            for i in range(k):
                ii=(i+1)%k;a=j*k
                f.append((a+i,a+ii,a+ii+k,a+i+k))
        u=[[(.5+(v[i][0]-x)/46.,.5+v[i][1]/265.) for i in p] for p in f]
        o=piece(c,tag+"_independent_swept_iron_floor_ski",(v,f,u),body)
        for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
        plate(c,tag+"_slotted_screen_ski_mount_block",rounded(x-14.6,x+14.6,28.1,53.9,6.4),-14.0,1.3,base)
        for name,y in (("rear",-105.5),("front",117.1)):
            coat_rect(c,tag+"_"+name+"_separate_floor_contact_pad",x-13.5,x+13.5,y-11.2,y+11.2,0.,5.61,pad,r=4.6,ed=0.)
        for i,y in enumerate((-18.6,17.5),1):
            zz=47.67 if i==1 else 47.94
            q=blank(circle(x,y,4.35,32),flat(zz),flat(zz+3.4))
            piece(c,tag+"_captive_ski_bolt_"+str(i),q,rim)

def top_x(x):return MESH_SH+MESH_RISE*math.sqrt(max(0.,1.-(x/MESH_W)**2))
def side_z(z):
    return MESH_W*math.sqrt(max(0.,1.-(max(0.,z-MESH_SH)/MESH_RISE)**2))

def specs():
    m=math.floor(MESH_W/PITCH)
    a=[(i,X0+i*PITCH,MESH_BOTTOM,top_x(X0+i*PITCH)) for i in range(-m,m+1)]
    b=[(j,Z0+j*PITCH,-side_z(Z0+j*PITCH),side_z(Z0+j*PITCH))
       for j in range(math.floor((MESH_SH+MESH_RISE-Z0)/PITCH)+1)]
    return a,b

def knots(a,b,origin):
    h=PITCH*.5
    seq=[origin+h*i for i in range(math.ceil((a-origin)/h),math.floor((b-origin)/h)+1)]
    return [a]+[p for p in seq if a+.10<p<b-.10]+[b]

def wave(p,i,hang):
    w=math.pi/PITCH;g=w*(p-(Z0 if hang else X0))
    a=(AMP if i%2==0 else -AMP)*(1. if hang else -1.)
    return a*math.cos(g),-a*w*math.sin(g)

def weave_strip(rows,hang):
    v=[];f=[];u=[]
    for i,axis,lo,hi in rows:
        ts=knots(lo,hi,Z0 if hang else X0);ix=len(v)
        for s in ts:
            y,yp=wave(s,i,hang)
            r=1./math.sqrt(1.+yp*yp)
            for j in range(SIDES):
                a=math.tau*j/SIDES
                k=WR*math.cos(a);t=WR*math.sin(a)
                v.append((axis+k,y+t*r,s-t*yp*r) if hang else (s-t*yp*r,y+t*r,axis+k))
        for k in range(len(ts)-1):
            b=ix+k*SIDES
            for j in range(SIDES):
                q=(j+1)%SIDES
                f.append((b+j,b+q,b+q+SIDES,b+j+SIDES))
                a0=j/SIDES;a1=(j+1)/SIDES;l=ts[k]/100.;h=ts[k+1]/100.
                u.append(((a0,l),(a1,l),(a1,h),(a0,h)))
        for j,end in enumerate((0,len(ts)-1)):
            n=ix+end*SIDES
            f.append(tuple(range(n,n+SIDES)))
            u.append(tuple((.5+.25*math.cos(math.tau*k/SIDES),.5+.25*math.sin(math.tau*k/SIDES)) for k in range(SIDES)))
    return v,f,u

def wires(c,m):
    for hang,rows in zip((True,False),specs()):
        for i in range(0,len(rows),BATCH):
            tag="Warp" if hang else "Weft"
            t=rows[i:i+BATCH]
            n=f"{tag}_{i//BATCH+1:02d}_independent_woven_wire_islands"
            o=piece(c,n,weave_strip(t,hang),m)
            o["independent_wire_count"]=len(t)
            for p in o.data.polygons:p.use_smooth=len(p.vertices)==4

def materials():
    return (mat("H039 Soot-brown • satin cast iron",.477,(.116,.083,.068),.52)[0],
            mat("H039 Tobacco bronze • narrow bright metal",.404,(.313,.208,.132),.63)[0],
            mat("H039 Smoke gray-brown • individual steel wires",.449,(.158,.126,.109),.53)[0],
            mat("H039 Deep roasted umber • hidden joins",.552,(.079,.057,.049),.41)[0],
            mat("H039 Coal umber • floor contact",.753,(.047,.041,.037))[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H039 Ember Veil • independent arched hearth mesh screen",sc.collection)
    c["references"]=list(REFS);c["scope"]="Concept geometry only, not a tested safety device."
    ms=materials();d=collection("01 • continuous freestanding outer frame and apron",c)
    border(d,ms);handle(d,ms)
    foot(collection("02 • independent swept stands and four pads",c),ms)
    wires(collection("03 • alternating actual wire warp and weft",c),ms[2])
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def cast(o,p,d,limit=90.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=limit/1000.)
    return tuple(1000.*v for v in o.matrix_world@q) if ok else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    ab=specs();counts=[len(a) for a in ab]
    ns=FIXED+sum((a+BATCH-1)//BATCH for a in counts)
    if len(obs)!=ns or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {ns}")
    out=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            m=min((q.calc_area() for q in bm.faces),default=0.)
            if bad or not o.data.uv_layers or vol<=0. or m<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={m}, UV={len(o.data.uv_layers)}")
            if n.startswith(("Warp_","Weft_")):
                a=ab[0 if n.startswith("Warp_") else 1]
                ix=(int(n.split("_")[1])-1)*BATCH
                euler=len(bm.verts)-len(bm.edges)+len(bm.faces)
                if euler!=2*len(a[ix:ix+BATCH]):raise ValueError(f"{n} lost actual wire islands")
            out.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    delta=[]
    vt,ht=ab;vs=[o for n,o in obs.items() if n.startswith("Warp_")]
    hs=[o for n,o in obs.items() if n.startswith("Weft_")]
    for j in (54,55):
        i=1;ix=next(k for k,q in enumerate(vt) if q[0]==i)
        x=vt[ix][1];z=ht[j][1]
        warp=obs[f"Warp_{ix//BATCH+1:02d}_independent_woven_wire_islands"]
        weft=obs[f"Weft_{j//BATCH+1:02d}_independent_woven_wire_islands"]
        a=cast(warp,(x,3.24,z),(0,-1,0),7.0)
        b=cast(weft,(x,3.24,z),(0,-1,0),7.0)
        if a is None or b is None:raise ValueError("woven centerline crossed without two wires")
        s=a[1]-b[1]
        close(s,2.*wave(z,i,True)[0],.055,"real over-under weave alternating height")
        delta.append(round(s,3))
    x=.5*PITCH;z=Z0+(54+.5)*PITCH
    if any(cast(o,(x,3.32,z),(0,-1,0),7.) is not None for o in vs+hs):
        raise ValueError("nominal mesh pore is blocked")
    for name,o in obs.items():
        if name.endswith("floor_contact_pad"):
            zz=1000.*min((o.matrix_world@v.co).z for v in o.data.vertices)
            close(zz,0.,.025,"free standing runner floor pads")
    return {"format":label,"passed":True,"parts":out,"woven_counts":counts,"actual_alternating_mm":delta,
            "nominal_weave_pitch_mm":PITCH,"scope":"Visualization only; not a tested fire safety device."}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=len(d["parts"]) or len(q.get("materials",[]))!=5:
            raise ValueError("separate material and mesh count required")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UVs missing")
        d["glb_materials"]=len(q["materials"])
    print("H039 QA "+json.dumps(d),flush=True)

def stage(sc,installed,mesh):
    c=collection("Photo only • mineral stone hearth and unlit recess",sc.collection)
    wall,_=mat("Photo only • smoky teal gray limewash",.873,(.119,.147,.151))
    floor,_=mat("Photo only • sand gray hearth stone",.843,(.195,.176,.149))
    coat_rect(c,"Photo warm stone floor",-2200.,2200.,-960.,2160.,-53.,-.39,floor,r=10.4,ed=0.)
    if not installed:
        coat_rect(c,"Photo plain warm mineral panel",-1550.,1550.,-386.,-349.,-2.,1690.,wall,r=8.6,ed=0.)
        return
    stucco,_=mat("Photo only • sandstone portal face",.816,(.241,.203,.166))
    firebrick,_=mat("Photo only • muted cocoa-gray recess brick",.892,(.133,.101,.086))
    ash,_=mat("Photo only • soft emberless mortar",.884,(.083,.064,.056))
    coat_rect(c,"Photo portal lintel",-760.,760.,-313.,-144.8,746.,951.,stucco,r=8.4,ed=0.)
    coat_rect(c,"Photo raised mantel",-851.,851.,-308.,-111.3,949.,990.,stucco,r=8.8,ed=0.)
    for s in (-1.,1.):
        a,b=sorted((s*462.,s*752.))
        coat_rect(c,"Photo limestone jamb",a,b,-410.,-144.2,-1.5,753.,stucco,r=8.6,ed=0.)
        a,b=sorted((s*752.,s*1990.))
        coat_rect(c,"Photo wall shoulder",a,b,-510.,-241.,-1.,1560.,wall,r=8.4,ed=0.)
    coat_rect(c,"Photo wall above lintel",-768.,768.,-506.,-244.,988.,1590.,wall,r=9.8,ed=0.)
    coat_rect(c,"Photo non-combusting dark mortar substrate",-479.,479.,-533.,-507.,-.5,761.,ash,r=4.6,ed=0.)
    for j in range(9):
        z=j*84.
        for i in range(6):
            x=-500.+i*181.+(j%2)*86.
            a=max(x,-463.);b=min(x+175.,463.)
            if b-a>15.:
                coat_rect(c,"Photo recess brick",a,b,-512.,-489.-(i%3)*.7,z+3.,z+79.8,firebrick,r=2.6,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view=="installed",a.view=="mesh")
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        q=bpy.context.preferences.addons["cycles"].preferences;q.compute_device_type="OPTIX";q.refresh_devices()
        if not any(d.type=="OPTIX" for d in q.devices):raise RuntimeError("OptiX unavailable")
        for d in q.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.77);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.23
    sc.world=bpy.data.worlds.new("Photo only • shaded warm household light")
    sc.world.use_nodes=True;g=sc.world.node_tree.nodes["Background"]
    g.inputs["Color"].default_value=(.536,.569,.604,1.);g.inputs["Strength"].default_value=.37
    for n,pos,pow,w,h,col,at in (
        ("warm sidelight",(-.748,.824,.986),68.,.64,.74,(1.,.862,.718),(-.10,.009,.371)),
        ("lighter neutral weave glint",(.533,.733,.657),32.,.47,.51,(.904,.959,1.),(.236,.008,.463)),
        ("cool skylight over arch",(.403,.163,1.158),28.,.56,.27,(.868,.925,1.),(.041,.004,.578)),
        ("short foot glint",(.514,.419,.315),12.,.31,.19,(1.,.926,.825),(.321,.041,.080))):
        bpy.ops.object.light_add(type="AREA",location=pos);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=pow;o.data.shape="RECTANGLE";o.data.size=w;o.data.size_y=h
        o.data.color=col;aim(o,at)
    if a.view=="hero":pos,focus,zoom=(.324,1.494,.74),(0.,.018,.355),1.142
    elif a.view=="mesh":pos,focus,zoom=(.495,.402,.579),(.409,.003,.522),.248
    elif a.view=="foot":pos,focus,zoom=(.59,.558,.267),(.306,.048,.071),.37
    else:pos,focus,zoom=(.563,2.10,.918),(0.,-.109,.472),1.607
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
