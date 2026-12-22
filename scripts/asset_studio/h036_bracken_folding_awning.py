"""H036 • Bracken, original semi-cassette exterior folding-arm window awning.
Functional precedents, not replicated products:
https://www.weinor.com/folding-arm-awnings/
https://www.markilux.com/en-us/awning/folding-arm-awning/markilux-6000
Geometry only: no wind, electrical, capacity, attachment or weather certification.
Both shaded open and compact folded poses use the same fixed-length arm solver.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
from tempfile import TemporaryDirectory
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle
from h009_city_stroller import panel_grid,pipe

ID="H036"
REFS=("https://www.weinor.com/folding-arm-awnings/",
      "https://www.markilux.com/en-us/awning/folding-arm-awning/markilux-6000")
TH=math.radians(15.)
C=math.cos(TH)
S=math.sin(TH)
M=S/C
YROLL,ZROLL,RR=96.,2050.,44.8
YBACK,ZBACK=YROLL+RR*S,ZROLL+RR*C
OPEN,FOLDED=1605.,285.
ROOTY=145.
ROOTX=1267.
ENDX=1263.
L1,L2=815.,807.
FHALF=1379.
MATN=("H036 • bronze powdercoat","H036 • tobacco-anodized aluminum",
      "H036 • bronze pin and thread ends","H036 • smoked rubber and bush",
      "H036 • cinnamon and oat woven canopy","H036 • soft cinnamon woven piping")
FIXED,ACTIVE=28,49
CUT="02 • Striped canopy, arms and draw rail — solved open"

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","folded","installed"),default="hero")
    p.add_argument("--size",default=1560,type=int);p.add_argument("--samples",default=48,type=int)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN; size 320–3000; samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("actual project checkout required")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("user asset must stay under the project's Studio directory")
    return a

def nominal(y):return ZBACK-M*(y-YBACK)
def armxyz(x,q,n=0.):
    y=ROOTY+q*C
    return x,y+n*S,nominal(y)-110.+n*C

def firm(front,sg):
    # Intersect exact circles in the pitch plane; choose the inward elbow per side.
    a=(sg*ROOTX,0.)
    b=(sg*ENDX,(front-17.-ROOTY)/C)
    dx,dy=b[0]-a[0],b[1]-a[1]
    d=math.hypot(dx,dy)
    if not abs(L1-L2)<d<L1+L2:raise ValueError("folding-arm reach")
    q=(L1*L1-L2*L2+d*d)/(2.*d)
    h=math.sqrt(L1*L1-q*q)
    e=(a[0]+q*dx/d-sg*h*dy/d,a[1]+q*dy/d+sg*h*dx/d)
    return a,e,b

def cloth_h(x,t,front):
    y=YBACK+(front-YBACK)*t
    sag=min(18.,(front-YBACK)*.012)
    return nominal(y)-sag*math.sin(math.pi*t)**2*(1.-.21*(x/FHALF)**2)

def piece(c,n,vfu,m,pose=lambda u,v,w:(u,v,w)):
    v,f,u=vfu
    return solid(n,[pose(*q) for q in v],f,u,m,c,(0.,0.))

def along_x(c,n,profile,a,b,m):
    return piece(c,n,blank(profile,flat(a),flat(b)),m,lambda y,z,x:(x,y,z))

def tube(c,n,x0,x1,y,z,ro,ri,m,tex=False):
    v,f,u=annulus(y,z,ro,ri,x0,x1,96)
    if tex:
        u=[]
        for face in f:
            t=[math.atan2(v[i][1]-z,v[i][0]-y)/math.tau%1. for i in face]
            if max(t)-min(t)>.5:t=[x+1. if x<.5 else x for x in t]
            u.append([(.5+v[i][2]/(2.*FHALF),a) for i,a in zip(face,t)])
    o=piece(c,n,(v,f,u),m,lambda y,z,x:(x,y,z))
    for p in o.data.polygons:p.use_smooth=True
    return o

def pin(c,n,at,lo,hi,r,m,inner=0.,sides=56):
    x,q=at
    if inner:vfu=annulus(0.,0.,r,inner,lo,hi,sides)
    else:vfu=blank(circle(0.,0.,r,sides),flat(lo),flat(hi))
    return piece(c,n,vfu,m,lambda i,j,k:armxyz(x+i,q+j,k))

def y_cyl(c,n,x,z,y0,y1,r,m,sides=40):
    return piece(c,n,blank(circle(x,z,r,sides),flat(y0),flat(y1)),m,lambda a,b,d:(a,d,b))

def arc_roof():
    # Oxide powder-coated rain eyebrow over independent roll, open beneath.
    arcs=[]
    for r in (66.,61.6):
        arcs.append([(YROLL+r*math.cos(math.radians(14.+i*154./48.)),
                      ZROLL+r*math.sin(math.radians(14.+i*154./48.))) for i in range(49)])
    return arcs[0]+arcs[1][::-1]

def rear(c,ms):
    body,edge,head,seal,fab,seam=ms
    along_x(c,"Rear_extruded_spine",rounded(20.,49.,1974.,2109.,10.6),-1434.,1434.,body)
    along_x(c,"Rain_eyebrow_open_shell",arc_roof(),-1442.,1442.,edge)
    for sg,label in ((-1.,"L"),(1.,"R")):
        a,b=sorted((sg*1439.,sg*1453.))
        along_x(c,label+"_independent_rear_cover",rounded(21.,163.,1976.,2117.,46.8),a,b,body)
        a,b=sorted((sg*1384.,sg*1443.))
        tube(c,label+"_roller_journal",a,b,YROLL,ZROLL,21.,10.,edge)
        a,b=sorted((sg*1421.,sg*1443.))
        tube(c,label+"_journal_bushing",a,b,YROLL,ZROLL,10.5,8.2,seal)
    tube(c,"Hollow_aluminum_roller_tube",-1423.,1423.,YROLL,ZROLL,37.,32.,head)
    tube(c,"Cinnamon_woven_wrap_on_roller",-FHALF,FHALF,YROLL,ZROLL,RR,36.7,fab,True)
    for tag,x in (("L",-1117.),("C",0.),("R",1117.)):
        coat_rect(c,tag+"_wall_mount_plate",x-40.,x+40.,1.2,19.8,1939.,2112.,body,r=8.2,ed=0.)
        yz=[(18.5,1974.),(48.,1984.),(57.,2005.),(45.4,2044.),(19.,2053.)]
        along_x(c,tag+"_cast_mount_saddle",yz,x-32.,x+32.,edge)
        for mark,z in (("upper",2093.),("lower",1962.)):
            y_cyl(c,tag+"_"+mark+"_washer",x,z,18.8,22.1,10.3,seal)
            y_cyl(c,tag+"_"+mark+"_cap",x,z,21.7,27.4,7.1,head,12)

def link(c,n,a,b,lo,hi,m,rib=None):
    # Tapered closed extrusion; independently modeled broad-face stiffener.
    dx,dy=b[0]-a[0],b[1]-a[1]
    d=math.hypot(dx,dy);ux,uy=dx/d,dy/d
    def coords(u,v,w):return armxyz(a[0]+u*ux-v*uy,a[1]+u*uy+v*ux,w)
    shape=[(18.,-10.),(29.,-18.),(57.,-20.1),(d-79.,-13.4),(d-32.,-11.5),(d-17.,-8.2),
           (d-17.,8.2),(d-32.,11.5),(d-79.,13.4),(57.,20.1),(29.,18.),(18.,10.)]
    piece(c,n,blank(shape,flat(lo),flat(hi)),m,coords)
    if rib is not None:
        p=rounded(47.,d-52.,-5.8,5.8,5.0)
        piece(c,n+"_long_facet_inset",blank(p,flat(lo-.64),flat(lo+.43)),rib,coords)

def arms(c,front,ms):
    body,edge,head,seal,fab,seam=ms
    for sg,tag in ((-1.,"L"),(1.,"R")):
        a,e,b=firm(front,sg)
        link(c,tag+"_root_cast_arm",a,e,1.65,16.6,body,edge)
        link(c,tag+"_forward_cast_arm",e,b,-15.7,-1.65,edge,body)
        x=a[0];z=armxyz(*a)[2]
        yz=[(44.,z-25.5),(72.,z-26.1),(131.5,z-16.4),(154.,z-7.94),(159.,z+13.42),(138.8,z+18.72),(44.,z+27.5)]
        along_x(c,tag+"_root_offset_to_cassette",yz,x-21.,x+21.,body)
        pin(c,tag+"_root_yoke",a,-13.6,1.87,25.9,body,8.4)
        pin(c,tag+"_root_upper_arm_eye",a,1.57,17.6,23.8,edge,8.4)
        pin(c,tag+"_root_pin",a,-13.2,19.0,8.1,head)
        pin(c,tag+"_root_pin_crown",a,17.7,20.6,12.7,head,0.,12)
        pin(c,tag+"_elbow_upper_eye",e,1.6,16.85,26.2,body,8.4)
        pin(c,tag+"_elbow_lower_eye",e,-16.1,-1.58,26.2,edge,8.4)
        pin(c,tag+"_elbow_spacer",e,-1.79,1.82,23.75,seal,8.4)
        pin(c,tag+"_elbow_axle",e,-18.7,18.6,8.1,head)
        pin(c,tag+"_elbow_upper_cap",e,16.68,19.2,13.05,head,0.,12)
        pin(c,tag+"_elbow_lower_cap",e,-19.33,-15.95,14.5,head,0.,12)
        pin(c,tag+"_front_eye",b,-16.1,-1.59,23.8,edge,8.4)
        pin(c,tag+"_front_rail_socket",b,-1.87,34.5,20.8,body,8.4)
        pin(c,tag+"_front_pin",b,-18.08,20.78,8.1,head)
        pin(c,tag+"_front_pin_cap",b,-19.4,-15.95,12.85,head,0.,12)

def cloth(c,front,ms):
    body,edge,head,seal,fab,seam=ms
    grid=[]
    for j in range(39):
        t=j/38.;y=YBACK+(front-YBACK)*t
        grid.append([(x,y,cloth_h(x,t,front)) for x in [-FHALF+2.*FHALF*i/52. for i in range(53)]])
    o=panel_grid(c,"Cinnamon_woven_canopy_tensioned_from_roller_to_draw_welt",grid,1.18,fab)
    # Apply continuous mm UV for constant stripes/seams and weave in both poses.
    uv=o.data.uv_layers.active
    for p in o.data.polygons:
        p.use_smooth=True
        for i in p.loop_indices:
            x,y,z=o.data.vertices[o.data.loops[i].vertex_index].co
            uv.data[i].uv=(.5+x*1000./(2.*FHALF),(y*1000.-YBACK)/1510.)
    for x,label in ((-1375.8,"L_outer"),(-828.,"L_gore"),(0.,"Center_gore"),(828.,"R_gore"),(1375.8,"R_outer")):
        ps=[(x,YBACK+(front-YBACK)*j/28.,cloth_h(x,j/28.,front)-.17) for j in range(29)]
        pipe(c,label+"_double_overlock_cord",ps,1.7 if "outer" in label else 1.1,seam,False)
    z=nominal(front)
    outer=rounded(front-40.,front+27.,z-96.,z-13.,20.4)
    inner=rounded(front-36.8,front+23.8,z-92.9,z-16.2,17.8)
    v=[(x,y,w) for p,x in ((outer,-1421.),(outer,1421.),(inner,1421.),(inner,-1421.)) for y,w in p]
    n=len(outer);faces=[]
    for k in range(4):
        for j in range(n):
            t=(j+1)%n;a=k*n;b=((k+1)%4)*n
            faces.append((a+j,a+t,b+t,b+j))
    uv=[[(.5+v[i][0]/2984.,.5+(v[i][1]-front)/112.+(v[i][2]-z)/220.) for i in face] for face in faces]
    piece(c,"Hollow_front_draw_bar", (v,faces,uv),body)
    along_x(c,"Front_soft_gasket_divider",rounded(front-29.,front+30.,z-58.,z-53.,2.16),-1416.,1416.,seal)
    along_x(c,"Front_welt_attachment_rail",rounded(front-4.5,front+11.2,z-19.,z+.65,5.7),-1404.,1404.,edge)
    for sg,label in ((-1.,"L"),(1.,"R")):
        a,b=sorted((sg*1417.9,sg*1431.))
        along_x(c,label+"_draw_bar_end_cap",rounded(front-40.4,front+28.,z-96.4,z-12.6,20.9),a,b,body)

def textile(out):
    m,b=mat(MATN[4],.77,(.48,.24,.151))
    n=2048
    gen=np.random.default_rng(360049)
    a=np.arange(n,dtype=np.float32)/n
    u=a[None,:];v=a[:,None]
    weave=np.sin(2.*math.pi*u*347.)*np.cos(2.*math.pi*v*259.)
    grain=lattice(gen,188,n)
    soft=lattice(gen,47,n)
    h=.5+.20*weave+.10*grain+.10*soft
    # Woven-in stripes, with a single slender cocoa line at the center of each oat stripe.
    x=np.abs(u-.5)
    oat=np.clip((.025-np.minimum(abs(x-.137),abs(x-.381)))/.004+.5,0.,1.)
    cocoa=np.clip((.0037-np.minimum(abs(x-.137),abs(x-.381)))/.0012+.5,0.,1.)
    red=np.array((.721,.458,.346),dtype=np.float32)
    flax=np.array((.801,.684,.531),dtype=np.float32)
    accent=np.array((.489,.296,.226),dtype=np.float32)
    rgb=red[None,None,:]*(1.-oat[...,None])+flax[None,None,:]*oat[...,None]
    rgb=rgb*(1.-cocoa[...,None])+accent[None,None,:]*cocoa[...,None]
    rgb=rgb+(h-.5)[...,None]*.20
    rough=np.repeat((.751+.13*h)[...,None],3,axis=2)
    gy,gx=np.gradient(h)
    norm=np.stack((-gx*.62,-gy*.62,np.ones_like(h)),axis=2)
    norm=norm/np.maximum(np.sqrt(np.sum(norm*norm,axis=2,keepdims=True)),1.e-8)*.5+.5
    nt=m.node_tree
    with TemporaryDirectory(prefix="texture_",dir=out) as tmp:
        for label,values,color,slot in (("BaseColor",rgb,True,"Base Color"),("Roughness",rough,False,"Roughness"),("Normal",norm,False,"Normal")):
            f=Path(tmp)/(label+".png");png(f,values)
            image=bpy.data.images.load(str(f),check_existing=False);image.name="H036 Awning "+label+" 2K"
            image.colorspace_settings.name="sRGB" if color else "Non-Color";image.pack()
            t=nt.nodes.new("ShaderNodeTexImage");t.image=image;t.extension="REPEAT"
            if label=="Normal":
                q=nt.nodes.new("ShaderNodeNormalMap");q.inputs["Strength"].default_value=.29
                nt.links.new(t.outputs["Color"],q.inputs["Color"]);nt.links.new(q.outputs["Normal"],b.inputs["Normal"])
            else:nt.links.new(t.outputs["Color"],b.inputs[slot])
    return m

def materials(out):
    return (mat(MATN[0],.457,(.117,.079,.058),.38)[0],mat(MATN[1],.402,(.225,.145,.097),.51)[0],
            mat(MATN[2],.352,(.321,.249,.177),.68)[0],mat(MATN[3],.778,(.069,.049,.038))[0],
            textile(out),mat(MATN[5],.825,(.397,.199,.143))[0])

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H036 Bracken • folding-arm awning",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Editable independent open assembly; rebuildable fixed-length folds for review; visual only."
    sta=collection("01 • Rain eyebrow, fixed brackets, hollow roll and journals",c)
    mov=collection(CUT,c)
    ms=materials(cfg.out);rear(sta,ms);cloth(mov,OPEN,ms);arms(mov,OPEN,ms)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def crosshit(o,point,direction,limit=300.):
    inv=o.matrix_world.inverted();orig=inv@Vector(tuple(p/1000. for p in point))
    d=inv.to_3x3()@Vector(direction)
    ok,p,*_=o.ray_cast(orig,d,distance=limit/1000.)
    return tuple(1000.*q for q in o.matrix_world@p) if ok else None

def center(o):
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    return tuple(500.*(min(p[i] for p in vs)+max(p[i] for p in vs)) for i in range(3))

def poses():
    values=[]
    for f in (FOLDED,620.,1080.,OPEN):
        l,e,r=firm(f,1.)
        close(math.dist(l,e),L1,.000001,"upper arm radius")
        close(math.dist(e,r),L2,.000001,"forward arm radius")
        if e[0]<350. or not ROOTY-1.<armxyz(*e)[1]<f+1.:raise ValueError("arm swing interference")
        values.append([f,round(e[0],3),round(armxyz(*e)[1],3),
                       round(math.degrees(math.acos((L1*L1+L2*L2-math.dist(l,r)**2)/(2.*L1*L2))),3)])
    return values

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=FIXED+ACTIVE or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {FIXED+ACTIVE}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((f.calc_area() for f in bm.faces),default=0.)
            if bad or vol<=0 or not o.data.uv_layers or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            rows.append((n,raw,bad,round(vol,11)))
        finally:bm.free()
    for sg,tag in ((-1.,"L"),(1.,"R")):
        a,e,b=firm(OPEN,sg)
        for name,joint,off in (("root_pin",a,2.9),("elbow_axle",e,-.05),("front_pin",b,1.35)):
            for va,vb in zip(center(obs[tag+"_"+name]),armxyz(*joint,off)):
                close(va,vb,.1,"actual hinge pin center")
        ob=obs[tag+"_elbow_upper_eye"]
        p=armxyz(*e,42.);d=(0.,-S,-C)
        if crosshit(ob,p,d,60.) is not None or crosshit(ob,(p[0]+17.,p[1],p[2]),d,60.) is None:
            raise ValueError("missing elbow bore or short cheek")
    for t in (.15,.50,.85):
        y=YBACK+(OPEN-YBACK)*t
        z=cloth_h(311.,t,OPEN)
        p=crosshit(obs["Cinnamon_woven_canopy_tensioned_from_roller_to_draw_welt"],(311.,y,z+62.),(0.,0.,-1.))
        if p is None:raise ValueError("canopy unspanned")
        close(p[2],z,.13,"actual pitched canopy deflection")
    p=crosshit(obs["Cinnamon_woven_wrap_on_roller"],(0.,YROLL+79.*S,ZROLL+79.*C),(0.,-S,-C))
    if p is None:raise ValueError("missing wrapped roller geometry")
    close(math.hypot(p[1]-YROLL,p[2]-ZROLL),RR,.04,"cloth tangent roll radius")
    return {"format":label,"passed":True,"parts":rows,"hinge_poses_y_x_y_angle":poses(),"canopy_sag_probe_mm":18.}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        ims=[i for i in bpy.data.images if i.name.startswith("H036 Awning ")]
        if len(ims)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in ims):
            raise ValueError("three packed native 2K canopy maps expected")
        d["native_2K_packed_images"]=len(ims)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            val=json.loads(p.read(k))
        if len(val.get("meshes",[]))!=FIXED+ACTIVE or len(val.get("images",[]))<3 or any("bufferView" not in i for i in val["images"]):
            raise ValueError("GLB geometry split or embedded images missing")
        d["glb_embedded_images"]=len(val["images"])
    print("H036 QA "+json.dumps(d),flush=True)

def stage(sc,installed):
    g=collection("Photo only • warm gray stucco facade and charcoal storefront witness",sc.collection)
    plaster,_=mat("Photo only • smoke clay stucco",.864,(.206,.162,.128))
    ground,_=mat("Photo only • warm stone pavers",.839,(.157,.132,.104))
    coat_rect(g,"Photo wall",-3600.,3600.,-160.,-.81,-30.,3480.,plaster,r=9.5,ed=0.)
    if not installed:return
    seal,_=mat("Photo only • warm charcoal window trim",.549,(.083,.071,.063),.19)
    pane,_=mat("Photo only • opaque storm green glass",.343,(.095,.128,.119),.62)
    wood,_=mat("Photo only • warm sandstone sill",.646,(.237,.175,.124))
    coat_rect(g,"Photo window dark backing",-1137.,1137.,.02,20.,323.,1886.,seal,r=7.5,ed=0.)
    coat_rect(g,"Photo pane center",-1094.,1094.,17.,34.,369.,1847.,pane,r=5.3,ed=0.)
    for x in (-1111.,0.,1111.):
        coat_rect(g,"Photo window stile",x-22.,x+22.,22.,49.,330.,1882.,seal,r=2.1,ed=0.)
    for z in (347.,1866.):
        coat_rect(g,"Photo window transom",-1129.,1129.,22.,51.,z-22.,z+22.,seal,r=2.1,ed=0.)
    coat_rect(g,"Photo carved shallow sill",-1180.,1180.,20.,146.,288.,333.,wood,r=3.8,ed=0.)
    coat_rect(g,"Photo patio base",-4200.,4200.,-120.,5200.,-88.,1.2,ground,r=7.8,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view=="folded" and a.format!="blend":raise ValueError("folded alternate photo uses editable native blend")
    load(a);sc=bpy.context.scene
    if a.view=="folded":
        c=bpy.data.collections[CUT]
        ms=tuple(bpy.data.materials[n] for n in MATN)
        for o in list(c.all_objects):bpy.data.objects.remove(o,do_unlink=True)
        cloth(c,FOLDED,ms);arms(c,FOLDED,ms);bpy.context.view_layer.update()
    stage(sc,a.view=="installed")
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        q=bpy.context.preferences.addons["cycles"].preferences;q.compute_device_type="OPTIX";q.refresh_devices()
        if not any(d.type=="OPTIX" for d in q.devices):raise RuntimeError("OptiX unavailable")
        for d in q.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.76);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.2
    sc.world=bpy.data.worlds.new("Photo only • muted late-afternoon exterior");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.574,.643,.700,1.)
    bg.inputs["Strength"].default_value=.49
    for pos,power,sz,col in (((-2.14,3.03,3.94),621.,1.84,(1.,.855,.684)),
                              ((2.47,2.57,2.65),315.,1.44,(.879,.935,1.)),
                              ((.23,2.16,.76),135.,1.09,(1.,.942,.85))):
        bpy.ops.object.light_add(type="AREA",location=pos);l=bpy.context.object
        l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col;aim(l,(0.,.72,1.82))
    if a.view=="hero":pos,foc,scale=(2.18,4.17,1.34),(0.,.77,1.83),3.58
    elif a.view=="folded":pos,foc,scale=(-1.57,3.12,1.23),(0.,.18,1.97),3.37
    elif a.view=="installed":pos,foc,scale=(2.92,5.86,2.71),(0.,.83,1.23),4.49
    else:
        a0,e,b=firm(OPEN,1.);x,y,z=armxyz(*e)
        pos=(x/1000.+.423,y/1000.+.74,z/1000.-.48);foc=(x/1000.,y/1000.,z/1000.+.072);scale=.81
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.data.clip_start=.002
    aim(cam,foc);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
