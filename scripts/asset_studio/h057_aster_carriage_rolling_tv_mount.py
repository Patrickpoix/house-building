"""H057 • Aster Carriage, an original domestic movable TV mounting stand.
Functional references, not architectural or manufacturer reproductions:
https://fitueyes.com/products/eiffel-ft65-tv-stand
https://vivo-us.com/collections/office-products/products/stand-tv09
Authentic geometry for a 400 by 300 mm aperture pattern and concept four-caster
base. This visual asset does not constitute a tested load rating or build advice.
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
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H057"
REFS=("https://fitueyes.com/products/eiffel-ft65-tv-stand","https://vivo-us.com/collections/office-products/products/stand-tv09")
Q=1200.
WHEELS=((-333.,221.,.0,"LF"),(333.,221.,.0,"RF"),(-333.,-221.,math.pi,"LB"),(333.,-221.,math.pi,"RB"))
TIREZ=35.56
TRAIL=-18.6
LEFT="L_true_vertical_VESA_slot_member"
RIGHT="R_true_vertical_VESA_slot_member"
MAST="Central_continuous_structural_hollow_olive_mast"
EXPECTED=84

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","installed","mount","casters","brake","rear"),default="hero")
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
def along(y,z,x):return x,y,z

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*p) for p in v],f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return flatpart(c,n,rounded(x-w,x+w,y-h,y+h,r),a,b,m,frame)

def cylinder(c,n,xy,a,b,ro,ri,m,frame=None):
    return (geom(c,n,*annulus(*xy,ro,ri,a,b,n=80),m,frame) if ri>0. else
            flatpart(c,n,circle(*xy,ro,80),a,b,m,frame))

def section_tube(c,n,rows,m):
    # (width, depth, radius, centerY, z). Uniform rings and UV stations.
    v=[(x,y+cy,z) for w,h,r,cy,z in rows for x,y in rounded(-w,w,-h,h,r)]
    k=len(v)//len(rows);f=[];uv=[]
    for j in range(len(rows)):
        a=j*k;b=(j+1)%len(rows)*k
        for i in range(k):
            q=(i+1)%k
            f.append((a+i,a+q,b+q,b+i))
            uv.append(((i/k,j/len(rows)),((i+1)/k,j/len(rows)),((i+1)/k,(j+1)/len(rows)),(i/k,(j+1)/len(rows))))
    o=geom(c,n,v,f,uv,m)
    for p in o.data.polygons:p.use_smooth=True
    return o

def spool(c,n,p,xy,m,frame,loop=False,seg=84):
    v=[];f=[];u=[]
    for r,d in p:
        for i in range(seg):
            q=i*math.tau/seg
            v.append((xy[0]+r*math.cos(q),xy[1]+r*math.sin(q),d))
    for j in range(len(p) if loop else len(p)-1):
        a=j*seg;b=(j+1)%len(p)*seg
        for i in range(seg):
            q=(i+1)%seg
            f.append((a+i,a+q,b+q,b+i))
            u.append(((i/seg,j/len(p)),((i+1)/seg,j/len(p)),((i+1)/seg,(j+1)/len(p)),(i/seg,(j+1)/len(p))))
    k=len(f)
    if not loop:
        for q in (tuple(range(seg-1,-1,-1)),tuple(range((len(p)-1)*seg,len(p)*seg))):
            f.append(q);u.append([(.5+(v[i][0]-xy[0])/100.,.5+(v[i][1]-xy[1])/100.) for i in q])
    o=geom(c,n,v,f,u,m,frame)
    for p in o.data.polygons:p.use_smooth=p.index<k
    return o

def wood_maps(n=1024):
    rng=np.random.default_rng(570088)
    x=(np.arange(n,dtype=np.float32)/n)[None,:]
    y=(np.arange(n,dtype=np.float32)/n)[:,None]
    drift=.047*np.sin(y*math.tau)+.013*np.sin(3.*y*math.tau+.6)
    a=lattice(rng,35,n);b=lattice(rng,186,n)
    v=x+drift+.0036*a
    light=(.5+.5*np.sin(math.tau*(58.*v+.23*np.sin(math.tau*6.*v))))**3
    grain=(.5+.5*np.sin(math.tau*(136.*v+.51*np.sin(math.tau*8.*v))))**9
    base=(1.+.03*a+.041*light-.07*grain+.009*b)[...,None]*np.array((.641,.434,.286),dtype=np.float32)
    h=.071*light-.072*grain+.015*b
    dx=.18*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))
    dy=.18*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    q=np.sqrt(1.+dx*dx+dy*dy)
    return base,np.stack((.5-.5*dx/q,.5+.5*dy/q,.5+.5/q),axis=-1)

def materials(out):
    olive=mat("H057 rubbed satin warm olive structural alloy",.485,(.164,.198,.119),.58)[0]
    dark=mat("H057 cocoa charcoal bracket powder coat",.562,(.081,.079,.060),.37)[0]
    cup=mat("H057 attractive subdued sand bronze accents",.422,(.325,.222,.138),.68)[0]
    steel=mat("H057 muted nickel steel visible fixings",.42,(.377,.367,.298),.71)[0]
    tire=mat("H057 actual dark olive thermal rubber caster tread",.79,(.069,.075,.065))[0]
    wood,b=mat("H057 warm quarter-sawn walnut wood trim",.525,(.362,.194,.090))
    nt=wood.node_tree;keep=[]
    with tempfile.TemporaryDirectory(prefix="_h057maps_",dir=out) as td:
        for key,pixels in zip(("BaseColor","Normal"),wood_maps()):
            p=Path(td)/("H057_Walnut_"+key+".png");png(p,pixels)
            im=bpy.data.images.load(str(p),check_existing=False)
            im.name="H057 walnut veneer "+key
            if key=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im;keep.append(t)
    nt.links.new(keep[0].outputs["Color"],b.inputs["Base Color"])
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap"
    nt.links.new(keep[1].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs["Normal"],b.inputs["Normal"])
    return olive,dark,cup,steel,tire,wood

def chassis(c,m):
    olive,dark,cup,steel,tire,wood=m
    for x,n in ((-317.,"L"),(317.,"R")):
        rr(c,n+"_broad_forward_back_caster_runner",x,0.,48.3,250.51,24.1,79.51,106.76,olive)
        rr(c,n+"_separate_walnut_runner_crown",x,0.,36.82,211.6,17.2,105.88,112.67,wood)
    for s,n in ((-1.,"L"),(1.,"R")):
        poly=[(20.,-96.),(106.,-91.),(225.,-46.2),(283.92,-25.1),(299.32,-17.34),(301.52,7.89),
              (285.37,22.04),(237.,20.21),(152.45,7.26),(69.21,17.85),(20.,34.2)]
        flatpart(c,n+"_angled_structural_rear_base_wing",[(s*a,b) for a,b in poly],83.77,101.63,olive)
    rr(c,"Main_heavy_center_mast_spread_base",0.,-41.82,91.8,65.31,19.13,76.79,114.42,dark)
    rr(c,"Mast_bonded_top_bronze_foot_flange",0.,-50.,68.32,53.69,17.37,113.31,124.09,cup)
    for x,y,n in ((-50.,-15.,"LF"),(50.,-15.,"RF"),(-50.,-86.,"LB"),(50.,-86.,"RB")):
        cylinder(c,n+"_base_retaining_bolt_head",(x,y),123.45,128.19,5.11,0.,steel)

def caster(c,m,x,y,phi,n):
    olive,dark,cup,steel,tire,wood=m
    co=math.cos(phi);si=math.sin(phi)
    def world(a,b,z):return x+co*a-si*b,y+si*a+co*b,z
    def wheel(a,b,d):return world(d,a,b)
    local=(TRAIL,TIREZ)
    spool(c,n+"_actual_independent_low_noise_rubber_tire",
          ((23.55,-12.28),(29.98,-12.9),(33.44,-11.15),(35.05,-8.54),(35.56,-5.33),
           (35.56,5.33),(35.05,8.54),(33.44,11.15),(29.98,12.9),(23.55,12.28),
           (22.61,10.86),(22.61,-10.86)),local,tire,wheel,True,seg=124)
    spool(c,n+"_separate_round_bronze_wheel_hub",((5.43,-11.11),(19.44,-11.4),(22.55,-10.24),
          (23.02,-8.31),(23.02,8.31),(22.55,10.24),(19.44,11.4),(5.43,11.11),
          (5.19,10.44),(5.19,-10.44)),local,cup,wheel,True)
    cylinder(c,n+"_actual_through_wheel_axle",local,-22.57,22.57,5.06,0.,steel,wheel)
    cylinder(c,n+"_actual_open_vertical_swivel_bearing",(0.,0.),60.04,76.54,17.35,8.31,cup,world)
    cylinder(c,n+"_fixed_kingpin_stem",(0.,0.),61.02,87.32,8.14,0.,steel,world)
    rr(c,n+"_bolt_plate_under_runner",0.,0.,24.12,24.12,7.86,75.64,82.73,dark,world)
    fork=((-24.53,31.53),(-26.77,40.51),(-24.8,53.03),(-16.84,61.16),(-5.56,67.16),
          (9.13,67.21),(14.95,62.86),(10.61,55.27),(-.91,48.46),(-5.84,35.35),
          (-6.25,31.83),(-10.16,27.71),(-21.34,28.06))
    for sign,k in ((-1.,"outerA"),(1.,"outerB")):
        a,b=sorted((sign*13.54,sign*19.92))
        flatpart(c,n+"_real_wheel_cup_fork_"+k,fork,a,b,dark,wheel)
    ped=((-18.13,-53.38),(-17.33,-39.14),(-11.77,-31.53),(11.81,-31.53),(17.46,-39.48),
         (18.1,-53.38),(13.83,-56.66),(-13.83,-56.66))
    def brake(a,b,z):return world(a,b,z+.24*(b+34.))
    flatpart(c,n+"_wide_locking_brake_foot_pedal",ped,57.84,62.2,olive,brake)
    cylinder(c,n+"_separate_actual_brake_pivot_pin",(TRAIL-13.17,59.21),-20.2,20.2,3.55,0.,steel,wheel)
    # The shoe is separate from the operating pedal and kept above the tire at rest.
    shape=((-44.91,65.47),(-42.34,63.95),(-41.28,64.41),(-40.86,66.92),(-42.74,69.50),
           (-45.17,69.09),(-52.21,62.21),(-52.46,57.33),(-50.55,57.21),(-47.01,63.09))
    flatpart(c,n+"_brake_shoe_real_local_tire_contact",shape,-8.88,8.88,tire,wheel)

def column(c,m):
    olive,dark,cup,steel,tire,wood=m
    rows=((42.1,34.28,12.8,-51.,121.06),(43.17,35.18,13.22,-51.,124.91),
         (43.17,35.18,13.22,-50.24,310.55),(42.13,34.11,12.66,-47.68,709.82),
         (38.93,32.27,11.07,-43.73,1103.51),(38.86,31.81,11.02,-43.13,1319.74),
         (34.25,27.92,10.04,-43.13,1319.74),(34.18,27.99,10.13,-43.85,1092.32),
         (37.47,29.51,11.39,-47.86,706.31),(38.56,30.48,12.08,-50.91,124.3),
         (37.99,29.94,11.87,-51.,121.06))
    section_tube(c,MAST,rows,olive)
    rr(c,"Removable_powdercoated_post_top_cap",0.,-43.13,38.78,31.82,11.1,1318.99,1327.7,dark)
    front=rounded(-42.4,42.4,160.18,1111.71,13.21)
    q=blank(front,flat(-19.31),flat(-10.35))
    # Match the gentle depth taper of the steel column. UV follows vertical grain.
    v,f,u=q
    u=[[(v[i][0]/149.,v[i][1]/955.) if k<2 else ui[j] for j,i in enumerate(face)]
       for k,(face,ui) in enumerate(zip(f,u,strict=True))]
    geom(c,"Front_warm_walnut_column_spine_panel",v,f,u,wood,lambda x,z,y:(x,y+.00312*(z-160.),z))
    for z,n in ((311.,"Lower"),(676.,"Middle"),(1019.,"Upper")):
        # Open front-facing C capture, functional cable loop aperture.
        # Ribs within one shape, not stylized cable attached from the photo.
        outer=[(-18.,-88.9),(-17.4,-101.2),(-12.2,-109.9),(-4.1,-113.8),(4.3,-113.8),
               (12.1,-109.9),(16.9,-102.3),(18.2,-88.8),(13.1,-88.7),(12.31,-99.83),
               (8.2,-106.13),(3.9,-108.89),(-4.3,-108.88),(-8.55,-106.25),(-12.19,-100.02),(-13.04,-88.7)]
        flatpart(c,n+"_open_back_cable_management_C_clip",outer,z-6.69,z+6.69,dark,
                 lambda x,y,d:(x,y+(.003*(d-310.)),d))
        rr(c,n+"_cable_clip_anchor",0.,z,22.17,10.78,4.48,-89.3+(z-310.)*.01,-74.75+(z-310.)*.009,cup,xz)
    rr(c,"Compact_walnut_docking_shelf_and_remote_tray",0.,30.11,151.8,91.4,19.14,639.36,658.37,wood)
    rr(c,"Dark_under_shelf_mechanical_bridge",0.,-5.17,97.73,34.2,12.2,623.85,641.04,dark)
    # Wide chest subframe projects beyond the column before the crossbars.
    rr(c,"Central_body_connection_plate",0.,Q,61.72,123.26,17.07,-15.14,7.61,dark,xz)
    for z,n in ((1129.,"Lower"),(1271.,"Upper")):
        rr(c,n+"_independent_forward_carrier_beam",0.,z,237.1,15.81,5.48,5.87,53.84,olive,xz)
        for x,nn in ((-100.,"L"),(100.,"R")):
            cylinder(c,n+"_"+nn+"_beam_end_visible_socket_bolt",(x,z),50.71,56.49,5.42,0.,steel,xz)

def mount(c,m):
    olive,dark,cup,steel,tire,wood=m
    for x,n,nn in ((-200.,"L",LEFT),(200.,"R",RIGHT)):
        qs=skin((-193.,0.,193.),((-150.,0.,17.2,4.61,4.58),(150.,0.,17.2,4.61,4.58)),
                62.48,69.61,(-18.47,18.47),steps=18)
        geom(c,nn,*qs,dark,lambda z,a,y:(x+a,y,z+Q))
        for z,k in ((1129.,"Lower"),(1271.,"Upper")):
            rr(c,n+"_"+k+"_positive_depth_beam_to_mount_clip",x,z,12.41,8.9,3.84,50.91,64.12,cup,xz)
        for z,k in ((1050.,"Lower"),(1350.,"Upper")):
            # Individual annular cushioned interface; maintains actual slot access.
            cylinder(c,n+"_"+k+"_soft_VESA_contact_pad",(x,z),69.3,72.12,8.57,4.45,tire,xz)

def product(c,m):
    chassis(collection("01 • Welded broad steel carriage and walnut runner crowns",c),m)
    w=collection("02 • Four separately editable swivel and locking wheel groups",c)
    for x,y,p,n in WHEELS:caster(collection(n+" • physical rolling caster",w),m,x,y,p,n)
    column(collection("03 • Warm mapped walnut mast and back cable captures",c),m)
    mount(collection("04 • Actual VESA slotted rails and isolating contact pads",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H057 Aster Carriage • modern rolling TV mount",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original concept; closed articulated components, a 400x300 mm measured aperture pattern, no load-rating or building instructions."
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
        raise ValueError(f"{len(obs)} meshes vs expected {EXPECTED}; stand only with no TV asset")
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
            if n in (LEFT,RIGHT) and e!=-2:raise ValueError("each VESA rail must be drilled twice")
            if n.endswith(("rubber_tire","wheel_hub","swivel_bearing")) and e!=0:
                raise ValueError(n+" must have a true axle or kingpin bore")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for x,n,prefix in ((-200.,LEFT,"L"),(200.,RIGHT,"R")):
        for z,k in ((1050.,"Lower"),(1350.,"Upper")):
            p=(x+.19,81.,z+.71)
            if cast(obs[n],p,(0.,-1.,0.),25.) is not None:
                raise ValueError("a real VESA opening blocked by material")
            if cast(obs[prefix+"_"+k+"_soft_VESA_contact_pad"],p,(0.,-1.,0.),15.) is not None:
                raise ValueError("a real VESA contact pad aperture blocked")
            s=cast(obs[n],(x+8.21,81.,z+.41),(0.,-1.,0.),27.)
            if s is None:raise ValueError("missing real slotted rail face")
            close(s[1],69.61,.065,"actual VESA rail seating plane")
    for x,y,p,n in WHEELS:
        o=obs[n+"_actual_independent_low_noise_rubber_tire"]
        vt=[o.matrix_world@v.co for v in o.data.vertices]
        close(1000.*min(v.z for v in vt),0.,.045,n+" actual floor rolling contact")
        center=(x-math.sin(p)*TRAIL,y+math.cos(p)*TRAIL,TIREZ)
        dr=(math.cos(p),math.sin(p),0.)
        start=(center[0]-37.*dr[0],center[1]-37.*dr[1],center[2])
        if cast(obs[n+"_separate_round_bronze_wheel_hub"],start,dr,74.) is not None:
            raise ValueError("wheel hub axis obstructed by solid hub material")
        if cast(obs[n+"_actual_through_wheel_axle"],start,dr,74.) is None:
            raise ValueError("wheel axle missing from actual bore")
    if cast(obs[MAST],(.2,-47.63,1333.),(0.,0.,-1.),1215.) is not None:
        raise ValueError("structural tube should remain hollow, not filled")
    return {"format":label,"passed":True,"parts":rows,"measured_mount_spacing_mm":[400,300],
            "floor_contact_wheels":4,"demo_screen_only":True,"not_a_load_rating":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        packed=[i.name for i in bpy.data.images if i.name.startswith("H057 walnut veneer ") and i.packed_file]
        if len(packed)!=2:raise ValueError("two packed walnut color and tangent textures")
        d["packed_walnut_maps"]=sorted(packed)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        w=[m for m in mats if m.get("name","").startswith("H057 warm quarter-sawn")]
        if len(q.get("meshes",[]))!=EXPECTED or len(w)!=1:raise ValueError("GLB part count or wood finishing")
        if "baseColorTexture" not in w[0].get("pbrMetallicRoughness",{}) or "normalTexture" not in w[0]:
            raise ValueError("GLB walnut maps not exported")
        if len(q.get("images",[]))<2 or any("bufferView" not in i for i in q["images"]):
            raise ValueError("GLB images must be embedded")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        d["glb_real_open_mount_and_walnut_maps"]=True
    print("H057 QA "+json.dumps(d),flush=True)

def photo_screen(c):
    dark,_=mat("Photo only • graphite display bezel",.479,(.065,.073,.072),.41)
    gray,_=mat("Photo only • blue gray antireflection control",.305,(.081,.135,.146),.22)
    back,_=mat("Photo only • back cabinet charcoal",.624,(.085,.099,.092),.17)
    accent,_=mat("Photo only • raised pale nickel bolts",.295,(.417,.388,.326),.69)
    cord,_=mat("Photo only • short charcoal media lead",.731,(.049,.052,.044))
    rr(c,"Photo only physical compatible flat display bezel",0.,Q,583.,333.5,13.11,78.4,101.75,dark,xz)
    rr(c,"Photo only inset antiglare screen",0.,Q+1.54,575.,324.13,7.21,101.59,102.49,gray,xz)
    rr(c,"Photo only central tapered VESA cover",0.,Q,306.2,226.8,22.16,71.97,80.32,back,xz)
    for x,n in ((-200.,"L"),(200.,"R")):
        for z,k in ((1050.,"Lower"),(1350.,"Upper")):
            cylinder(c,"Photo only VESA "+n+" "+k+" screw demonstration",(x,z),57.51,79.45,3.7,0.,accent,xz)
            cylinder(c,"Photo only VESA "+n+" "+k+" seating washer",(x,z),59.79,63.16,9.1,3.8,accent,xz)
    pts=((83.5,73.2,1039.),(64.2,41.08,998.23),(32.4,-39.81,930.72),(3.79,-94.68,865.31),
         (.98,-105.,750.3),(.39,-102.8,652.3),(1.54,-104.25,400.31),(13.62,-106.1,295.77),
         (38.9,-109.51,218.39),(41.62,-125.23,152.61))
    pipe(c,"Photo only short unpowered display cable",pts,2.71,cord,False)

def stage(sc,view):
    c=collection("Photo only • rolling mount domestic scale witness",sc.collection)
    wall,_=mat("Photo only • dark blue-green architectural felt",.818,(.101,.148,.155))
    floor,_=mat("Photo only • dusky gray-oiled plank floor",.782,(.16,.142,.116))
    y0,y1=(731.,757.) if view=="rear" else (-751.,-725.)
    coat_rect(c,"Photo only slate living wall",-1712.,1712.,y0,y1,-18.,2250.,wall,r=11.2,ed=0.)
    coat_rect(c,"Photo only matte floor",-1790.,1790.,-1850.,1660.,-23.,-.15,floor,r=7.65,ed=0.)
    if view in ("installed","rear"):photo_screen(c)

def lock_photo(sc):
    # Authored finite pedal demonstration. Shape positions change in photo memory only.
    for x,y,p,n in WHEELS[:2]:
        q=Vector((x*.001,(y+TRAIL-13.17)*.001,.05921))
        m=Matrix.Translation(q)@Matrix.Rotation(math.radians(13.5),4,"X")@Matrix.Translation(-q)
        for k in ("_wide_locking_brake_foot_pedal","_brake_shoe_real_local_tire_contact"):
            o=sc.objects[n+k];o.matrix_world=m@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="brake":lock_photo(sc)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=7
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    ratio=1.08 if a.view in ("hero","installed","rear") else .78
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.12
    sc.world=bpy.data.worlds.new("Photo only • quiet gray-blue room");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.472,.55,.592,1.)
    bg.inputs["Strength"].default_value=.36
    sign=-1. if a.view=="rear" else 1.
    for label,p,w,ws,hs,col,look in (
        ("Warm walnut grazing large key",(-.846,sign*.937,1.704),182.,.58,1.11,(1.,.86,.707),(0.,.01,.744)),
        ("Cool wide edge",(.703,sign*.657,1.402),113.,.38,.877,(.822,.93,1.),(.0,-.028,.777)),
        ("Soft base raked floor accent",(-.531,.488,.28),22.61,.21,.38,(1.,.944,.826),(-.22,.118,.063)),
        ("Rear joinery detail rectangle",(.243,-.769,1.235),83.1,.29,.469,(.924,.956,1.),(.0,-.01,1.14))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="installed":pos,look,zoom=(.552,2.123,1.109),(.0,.02,.757),1.733
    elif a.view=="rear":pos,look,zoom=(.627,-1.899,1.184),(.0,.0,.751),1.678
    elif a.view=="mount":pos,look,zoom=(.19,.538,1.376),(.013,.03,1.205),.544
    elif a.view=="casters":pos,look,zoom=(-.519,.632,.352),(-.214,.077,.092),.696
    elif a.view=="brake":pos,look,zoom=(-.432,.332,.182),(-.333,.192,.053),.195
    else:pos,look,zoom=(.597,1.69,1.094),(.0,.005,.695),1.466
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
