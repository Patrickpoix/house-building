"""H056 • Loam Cinema, original manual retractable 16:9 projection screen.
Reference mechanics and visual framing, not reproduction:
https://www.legrandav.com/-/media/images/dalite/product/series/resources/model_b/model-b-productsheet.ashx
https://elitescreens.com/products/spectrum-series/
Original warm sand cassette, weighted hem, black-backed matte carrier and cotton
pull loop. A developed geometric laminate, not a spring-force or screen gain model.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H056"
REFS=("https://www.legrandav.com/-/media/images/dalite/product/series/resources/model_b/model-b-productsheet.ashx",
      "https://elitescreens.com/products/spectrum-series/")
CASE="Continuous_almond_metal_cassette_with_real_drop_slot"
CORE="Real_cassette_hollow_axial_roll_core"
CLOTH="One_continuous_black_backed_roll_up_projection_laminate"
HEM="Hem_dark_aluminum_weighted_rail_with_open_upper_track"
AU=880.;AH=990.;SX=914.;ST=152.
TH=0.54
RA=25.41
PY=58.0
PITCH=.91/math.tau
ANGLE=math.tau*.82
DROP=1184.
CLOSED=69.
EXPECTED=22
PROFILE=((15.,-35.),(12.2,-32.),(10.1,-25.2),(9.79,30.82),(12.42,38.48),(17.72,44.21),
       (26.74,48.22),(86.7,48.22),(99.63,45.31),(108.62,39.98),(112.61,33.28),
       (114.0,24.31),(114.,-25.38),(111.89,-33.38),(108.93,-37.58),(98.12,-38.83),
       (96.04,-37.22),(96.17,-34.93),(105.49,-34.02),(108.2,-29.91),(110.17,-23.83),
       (110.29,23.17),(108.95,32.31),(105.32,37.2),(96.19,42.2),(85.89,44.33),
       (27.06,44.49),(19.24,40.79),(15.65,35.44),(13.64,29.72),(13.59,-22.53),
       (15.2,-29.94),(18.31,-32.92),(67.81,-33.12),(70.26,-34.98),(70.16,-37.44),
       (68.43,-38.59),(19.21,-38.22))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","rolled","install","slot","hem","cinema"),default="hero")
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
def along(u,v,x):return x,u,v

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*a) for a in v],f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return flatpart(c,n,rounded(x-w,x+w,y-h,y+h,r),a,b,m,frame)

def rod(c,n,a,b,y,z,ro,ri,m):
    if ri==0.:return flatpart(c,n,circle(y,z,ro,84),a,b,m,along)
    return geom(c,n,*annulus(y,z,ro,ri,a,b,n=96),m,along)

def arc_length(t):
    # Archimedean developed length, using physical nonzero pitch per turn.
    def f(r):return .5*(r*math.sqrt(r*r+PITCH*PITCH)+PITCH*PITCH*math.asinh(r/PITCH))/PITCH
    return f(RA+PITCH*t)-f(RA)

TOTAL=DROP+arc_length(ANGLE)
def angle_at(drop):
    if abs(drop-DROP)<1.e-11:return ANGLE
    lo,hi=0.,math.tau*12.
    for _ in range(62):
        b=(lo+hi)*.5
        if arc_length(b)+drop>TOTAL:hi=b
        else:lo=b
    return (lo+hi)*.5

def shade_y(drop):return PY+RA+PITCH*angle_at(drop)

def marks(drop):
    angle=angle_at(drop)
    z=[0.,-18.,-37.8,-46.4,-drop]
    arc=arc_length(angle)
    # The exact image boundaries are fixed in material coordinates, not slide-scaled.
    for t in (TOTAL-DROP+ST,TOTAL-DROP+ST+AH):
        h=arc-t
        if -drop+.062<h<-.062:z.append(h)
    for j in range(1,29):
        q=-drop*j/29.
        if all(abs(q-k)>.052 for k in z):z.append(q)
    return sorted({max(-drop,x) for x in z},reverse=True)

def paths(drop):
    a=angle_at(drop);last=arc_length(a);rad=RA+PITCH*a
    rows=[]
    k=max(24,math.ceil(a/(math.pi/39.)))
    samples=[a*i/k for i in range(k)]
    for d in (TOTAL-DROP+ST,TOTAL-DROP+ST+AH):
        if .002<d<last-.002:
            t=angle_at(TOTAL-d)
            samples=[q for q in samples if abs(t-q)>.001]
            samples.append(t)
    for t in sorted(samples):
        ang=t-a;r=RA+PITCH*t
        yy=PY+r*math.cos(ang);z=-r*math.sin(ang)
        dy=PITCH*math.cos(ang)-r*math.sin(ang)
        dz=-PITCH*math.sin(ang)-r*math.cos(ang)
        d=math.hypot(dy,dz)
        rows.append((yy,z,-dz/d,dy/d,arc_length(t),False))
    for z in marks(drop):
        rows.append((PY+rad,z,1.,0.,last-z,True))
    return rows

def fold_shift(x,z,drop):
    if z>0.:return 0.
    return .39*(1.-(x/SX)**2)*math.sin(math.pi*min(1.,max(0.,-z/drop)))**2

def laminate(c,m,drop):
    matte,cross,back=m
    xs=(-SX,-910.,-AU,-660.,-440.,-220.,0.,220.,440.,660.,AU,910.,SX)
    v=[];f=[];uv=[];mats=[]
    ps=paths(drop);n=len(xs);j=len(ps);k=j*n
    for sign in (1.,-1.):
        for y,z,ny,nz,arc,straight in ps:
            for x in xs:
                f0=fold_shift(x,z,drop) if straight else 0.
                v.append((x,y+ny*TH*.5*sign+f0,z+nz*TH*.5*sign))
    def chart(index):
        i=index%n;jj=(index//n)%j
        ar=ps[jj][4]
        return ((xs[i]+SX)/186.,ar/186.)
    def add(face,m,u=None):
        f.append(face);uv.append([chart(i) for i in face] if u is None else u);mats.append(m)
    begin=TOTAL-DROP+ST;end=begin+AH
    for aj in range(j-1):
        a=aj*n;b=a+n;d=(ps[aj][4]+ps[aj+1][4])*.5
        for i in range(n-1):
            vf=(a+i,a+i+1,b+i+1,b+i)
            add(vf,0 if abs((xs[i]+xs[i+1])*.5)<AU and begin<d<end else 1)
            add(tuple(k+x for x in reversed(vf)),2)
        for i in (0,n-1):
            v0=ps[aj][4]/186.;v1=ps[aj+1][4]/186.
            add((a+i,k+a+i,k+b+i,b+i),1,((0.,v0),(TH/186.,v0),(TH/186.,v1),(0.,v1)))
    for a in (0,(j-1)*n):
        for i in range(n-1):
            u0=(xs[i]+SX)/186.;u1=(xs[i+1]+SX)/186.
            add((a+i,k+a+i,k+a+i+1,a+i+1),1,((u0,0.),(u0,TH/186.),(u1,TH/186.),(u1,0.)))
    o=geom(c,CLOTH,v,f,uv,matte)
    o.data.materials.append(cross);o.data.materials.append(back)
    lookup={frozenset(a):k for a,k in zip(f,mats,strict=True)}
    for p in o.data.polygons:
        p.material_index=lookup[frozenset(p.vertices)]
        p.use_smooth=p.material_index in {0,2}
    return o

def fixed(c,m):
    metal,trim,dark,steel,rope,wood,matte,mask,back=m
    flatpart(c,CASE,PROFILE,-944.7,944.7,metal,along)
    rr(c,"Fine_champagne_front_cassette_trim",0.,8.,941.7,6.71,5.11,113.87,116.07,trim,xz)
    rr(c,"Rear_cassette_wall_hanger_track",0.,5.72,965.,9.11,6.13,5.28,11.42,dark,xz)
    rod(c,CORE,-922.9,922.9,PY,0.,25.0,21.4,steel)
    rod(c,"Internal_spring_axis_core_witness",-940.1,940.1,PY,0.,9.76,0.,steel)
    for sign,n in ((-1,"L"),(1,"R")):
        a,b=sorted((sign*940.64,sign*952.41))
        panel=rounded(10.02,113.46,-38.67,47.91,9.22)
        flatpart(c,n+"_separate_cassette_service_cap",panel,a,b,metal,along)
        a,b=sorted((sign*922.45,sign*941.0))
        rod(c,n+"_open_roll_spindle_sleeve",a,b,PY,0.,20.14,10.16,dark)
        a,b=sorted((sign*937.88,sign*941.22))
        rod(c,n+"_inner_motion_reserve_spring_collared_washer",a,b,PY,0.,15.95,9.85,steel)
    for x,n in ((-721.,"L"),(721.,"R")):
        h=((x,14.,5.10,5.10,5.10),)
        limits=(x-32.,x+32.)
        geom(c,n+"_wall_anchor_bracket_with_real_through_eye",
             *skin(limits,h,0.,5.61,(-7.8,33.8),steps=16),steel,xz)

def movable(c,m,drop):
    metal,trim,dark,steel,rope,wood,matte,mask,back=m
    laminate(c,(matte,mask,back),drop)
    y=shade_y(drop);z=-drop+.98
    rail=((-13.13,-13.2),(-15.21,-10.8),(-15.66,-8.),(-15.66,2.3),(-13.8,5.12),
          (-9.3,6.91),(-2.61,6.91),(-2.31,4.55),(-8.57,4.47),(-10.51,2.79),
          (-10.29,-8.36),(-7.84,-10.23),(7.99,-10.23),(10.54,-8.14),(10.53,3.18),
          (8.79,4.81),(2.47,4.89),(2.66,6.96),(9.9,6.96),(14.,4.8),(15.75,1.69),
          (15.78,-8.03),(14.62,-11.44),(11.81,-13.2))
    flatpart(c,HEM,[(y+a,z+b) for a,b in rail],-930.51,930.51,dark,along)
    flatpart(c,"Actual_internal_independent_steel_ballast_in_hem",
             rounded(y-7.64,y+7.64,z-9.56,z-4.19,2.1),-918.81,918.81,steel,along)
    flatpart(c,"Internal_rubber_spline_captures_bottom_of_cloth",
             rounded(y-2.13,y+2.13,z-3.64,z+3.22,1.88),-913.62,913.62,rope,along)
    for sign,n in ((-1,"L"),(1,"R")):
        a,b=sorted((sign*929.61,sign*937.5))
        flatpart(c,n+"_individual_bottom_rail_end_shoe",
                 rounded(y-15.77,y+15.82,z-13.32,z+6.9,5.47),a,b,trim,along)
    rr(c,"Center_pull_mount_milled_hem_clip",0.,y-.24,16.95,7.97,4.48,z-16.38,z-11.13,steel)
    a=[(-5.2,y,z-14.33),(-7.87,y,z-28.42),(-12.83,y+.97,z-42.74),(-19.1,y+1.91,z-56.12),
       (-21.04,y+2.77,z-72.26),(-14.33,y+1.97,z-85.27),(0.,y+1.12,z-91.88),
       (13.57,y+.72,z-86.9),(20.81,y+1.12,z-74.89),(19.99,y+1.84,z-59.65),
       (13.12,y+1.73,z-44.65),(8.36,y+.82,z-28.61),(5.38,y,z-14.13)]
    pipe(c,"Continuous_cotton_retrieval_loop",a,1.54,rope,True,reference=(0.,1.,0.))
    rr(c,"Small_warm_oiled_wood_pull_grip",0.,y+1.02,13.9,5.24,4.89,z-95.27,z-86.14,wood)

def woven(n=1024):
    rng=np.random.default_rng(566536)
    q=np.arange(n,dtype=np.float32)/n
    u=q[None,:];v=q[:,None]
    a=1.0+.021*lattice(rng,33,n)+.010*lattice(rng,207,n)
    stripes=.50+.50*np.sin(math.tau*(174*u+.17*np.sin(math.tau*174*v)))
    cross=.50+.50*np.sin(math.tau*(174*v+.19*np.sin(math.tau*174*u)))
    f=a+.013*stripes+.012*cross
    im=f[...,None]*np.asarray((.807,.799,.777),dtype=np.float32)
    h=.04*stripes+.039*cross
    dx=.15*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))
    dy=.15*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    nz=np.sqrt(1.+dx**2+dy**2)
    normal=np.stack((.5-.5*dx/nz,.5+.5*dy/nz,.5+.5/nz),axis=-1)
    return im,normal

def materials(out):
    metal=mat("H056 soft wheat powder coat on cassette",.49,(.342,.253,.176),.25)[0]
    trim=mat("H056 low sheen warm bronze trim",.406,(.328,.218,.137),.65)[0]
    dark=mat("H056 olive charcoal weighted hem",.496,(.091,.101,.078),.52)[0]
    steel=mat("H056 softly dulled silver structural spindle",.517,(.318,.331,.286),.68)[0]
    rope=mat("H056 coal brown woven cotton pull and spline",.78,(.086,.068,.048))[0]
    wood=mat("H056 oiled warm walnut pull toggle",.506,(.231,.116,.067))[0]
    matte,b=mat("H056 cream-neutral mineral matte image area",.871,(.619,.601,.564))
    mask=mat("H056 warm coal light-absorbing perimeter",.904,(.052,.047,.041))[0]
    back=mat("H056 entire dark backing lamination",.915,(.072,.072,.067))[0]
    nt=matte.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h056maps_",dir=out) as td:
        for key,pixels in zip(("Color","Normal"),woven()):
            p=Path(td)/("H056_OpticalWear_"+key+".png");png(p,pixels)
            im=bpy.data.images.load(str(p),check_existing=False)
            im.name="H056 mineral matte carrier "+key
            if key=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im;maps.append(t)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap"
    nt.links.new(maps[1].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs["Normal"],b.inputs["Normal"])
    return metal,trim,dark,steel,rope,wood,matte,mask,back

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H056 Loam Cinema • wall-mounted retractable image screen",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original manually retractable matte screen with one continuous developed length. No optical gain or spring forces claimed."
    m=materials(a.out)
    fixed(collection("01 • Pierced top cassette, axis and wall receiver",c),m)
    movable(collection("02 • Canonical length-preserved deployable curtain",c),m,DROP)
    bpy.context.view_layer.update();verify("preflight")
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
        raise ValueError(f"{len(obs)} mesh count vs old {EXPECTED}; products only")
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
            if n==CLOTH and len(bm.verts)-len(bm.edges)+len(bm.faces)!=2:
                raise ValueError("laminate must be one connected sheet with sealed outer edges")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    o=obs[CLOTH];me=o.data
    im=[p for p in me.polygons if me.materials[p.material_index].name.startswith("H056 cream-neutral")]
    if not im:raise ValueError("real optical image face material missing")
    pt=[o.matrix_world@me.vertices[v].co for p in im for v in p.vertices]
    xx=[v.x*1000. for v in pt];zs=[v.z*1000. for v in pt]
    width=max(xx)-min(xx);height=max(zs)-min(zs)
    close(width,2.*AU,.10,"real screen aperture width")
    close(height,AH,.1,"real screen aperture height")
    y=shade_y(DROP)
    for m in (-781.,-.37,709.):
        if cast(obs[CASE],(m,y,-53.),(0.,0.,1.),48.) is not None:
            raise ValueError("slotted cassette is physically blocked along media drop path")
    p=cast(o,(1.03,y+4.,-842.),(0.,-1.,0.),10.)
    q=cast(o,(1.03,y-4.,-842.),(0.,1.,0.),10.)
    if p is None or q is None:raise ValueError("true laminate walls missing")
    close(p[1]-q[1],TH,.016,"actual front-to-back sheet thickness")
    tip=1000.*min((o.matrix_world@v.co).z for v in me.vertices)
    close(tip,-DROP,.055,"actual hem termination")
    c=cast(obs[HEM],(0.,y+22.,-DROP+.90),(0.,-1.,0.),47.)
    if c is None:raise ValueError("actual weighted hem channel absent")
    close(arc_length(angle_at(CLOSED))+CLOSED,TOTAL,1.e-9,"developed length of both states")
    return {"format":label,"passed":True,"parts":rows,"actual_16_9_image_mm":[round(width,2),round(height,2)],
            "developed_laminate_length_mm":round(TOTAL,3),"vertical_travel_mm":DROP-CLOSED,
            "rolled_state_preserves_same_length":True,"film_image_not_in_asset":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        packed=[i.name for i in bpy.data.images if i.name.startswith("H056 mineral matte") and i.packed_file]
        if len(packed)!=2:raise ValueError("packed optical fabric color and normal required")
        d["packed_matte_cloth_textures"]=sorted(packed)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        target=[m for m in mats if m.get("name","").startswith("H056 cream-neutral")]
        if len(q.get("meshes",[]))!=EXPECTED or len(target)!=1:
            raise ValueError("actual GLB optical carrier or assembly count")
        if "baseColorTexture" not in target[0].get("pbrMetallicRoughness",{}) or "normalTexture" not in target[0]:
            raise ValueError("GLB fabric requires its baked color and tangent normal")
        if len(q.get("images",[]))<2 or any("bufferView" not in i for i in q["images"]):
            raise ValueError("GLB images must be embedded")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        d["glb_integral_screen_materials_and_physical_slot"]=True
    print("H056 QA "+json.dumps(d),flush=True)

def film(c):
    # Photo-only continuous image from analytic shapes on a real marked image area.
    # No film brand, copyrighted clip, exposure or reflectance claim.
    y=shade_y(DROP)
    h,w=540,960
    uu=np.linspace(-1.,1.,w,dtype=np.float32)[None,:];vv=np.linspace(-1.,1.,h,dtype=np.float32)[:,None]
    haze=np.broadcast_to(np.clip(.39+.29*vv,0.,1.),(h,w))
    rgb=np.array((.258,.356,.437),dtype=np.float32)*(1.+.58*haze[...,None])
    def patch(m,col):
        np.copyto(rgb,np.array(col,dtype=np.float32),where=m[...,None])
    patch(((uu+.45)**2+(vv-.49)**2*.322)<.045,(.79,.44,.25))
    p=.12+.14*np.sin(5.71*uu+.59)+.1*np.cos(11.3*uu-.94)+.16*np.exp(-((uu-.42)/.18)**2)
    patch(vv<p,(.214,.303,.38))
    p=-.195+.12*np.sin(4.4*uu-1.21)+.092*np.cos(8.04*uu+.42)
    patch(vv<p,(.117,.207,.235))
    p=-.486+.06*np.sin(4.*uu+.21)+.041*np.cos(11.25*uu+.32)
    patch(vv<p,(.203,.319,.362))
    for i in range(7):
        band=-.61-i*.031;width=.147+i*.014
        patch((abs(vv-band)<.004)*(abs(uu+.45-.02*np.sin(1.4*i))<width),(.48,.324,.24))
    p=-.854+.05*np.sin(5.21*uu+1.7)+.035*np.cos(13.5*uu-.29)
    patch(vv<p,(.081,.155,.184))
    m,b=mat("Photo only original film valley demonstration",.854,(.28,.35,.42))
    im=bpy.data.images.new("Photo only original Silt Reach 16:9 frame",width=w,height=h,alpha=True,float_buffer=True)
    rgba=np.concatenate((np.power(rgb,1.8),np.ones((h,w,1),dtype=np.float32)),axis=2)
    im.pixels.foreach_set(rgba.ravel())
    nt=m.node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
    nt.links.new(t.outputs["Color"],b.inputs["Base Color"])
    nt.links.new(t.outputs["Color"],b.inputs["Emission Color"]);b.inputs["Emission Strength"].default_value=.87
    v=[];f=[];uv=[];n=20
    for j in range(n+1):
        z=-ST-AH+j*AH/n
        for i in range(n+1):
            x=-AU+2.*AU*i/n
            v.append((x,y+TH*.5+.038+fold_shift(x,z,DROP),z))
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i;q=(a+1,a,a+n+1,a+n+2);f.append(q)
            uv.append((((i+1)/n,j/n),(i/n,j/n),(i/n,(j+1)/n),((i+1)/n,(j+1)/n)))
    # Photo surface only. Archive geometry is never touched and the file is not saved.
    mesh=bpy.data.meshes.new("Photo only flat 16:9 demo face")
    mesh.from_pydata([(x*.001,y*.001,z*.001) for x,y,z in v],[],f);mesh.update()
    ip=mesh.uv_layers.new()
    for p,values in zip(mesh.polygons,uv,strict=True):
        for i,n in zip(p.loop_indices,values):ip.data[i].uv=n
    mesh.materials.append(m)
    o=bpy.data.objects.new("Photo only original projected landscape witness",mesh);c.objects.link(o)

def stage(sc,view):
    c=collection("Photo only • warm slate cinema room",sc.collection)
    wall,_=mat("Photo only warm sage charcoal wall",.865,(.095,.139,.144))
    floor,_=mat("Photo only ambient walnut floor",.766,(.161,.123,.092))
    coat_rect(c,"Photo only flat slate wall",-1812.,1812.,-49.,-.07,-1620.,700.,wall,r=14.25,ed=0.)
    coat_rect(c,"Photo only soft warm floor",-1950.,1950.,-270.,2021.,-1510.,-1482.,floor,r=11.21,ed=0.)
    if view=="cinema":film(c)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view in ("rolled","slot","cinema") and a.format!="blend":raise ValueError("native named material stages only")
    load(a);sc=bpy.context.scene
    if a.view=="rolled":
        c=bpy.data.collections["02 • Canonical length-preserved deployable curtain"]
        m=[bpy.data.materials[name] for name in (
            "H056 soft wheat powder coat on cassette","H056 low sheen warm bronze trim",
            "H056 olive charcoal weighted hem","H056 softly dulled silver structural spindle",
            "H056 coal brown woven cotton pull and spline","H056 oiled warm walnut pull toggle",
            "H056 cream-neutral mineral matte image area","H056 warm coal light-absorbing perimeter",
            "H056 entire dark backing lamination")]
        for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
        movable(c,m,CLOSED)
    if a.view=="slot":
        for n in ("R_separate_cassette_service_cap","Fine_champagne_front_cassette_trim",CASE):
            o=sc.objects[n];bpy.data.objects.remove(o,do_unlink=True)
        c=collection("Photo only technical cutaway cassette lip",sc.collection)
        metal=bpy.data.materials["H056 soft wheat powder coat on cassette"]
        flatpart(c,"Photo only original casing cropped back 206mm",PROFILE,-944.7,738.7,metal,along)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=7
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    ratios={"hero":.83,"rolled":.42,"slot":.79,"hem":.80,"install":.82,"cinema":.81}
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratios[a.view])
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.12
    sc.world=bpy.data.worlds.new("Photo only • soft gray sunlight outside gallery");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.45,.536,.581,1.)
    bg.inputs["Strength"].default_value=.18 if a.view=="cinema" else .34
    for label,p,w,ws,hs,col,look in (
        ("Warm grazing case key",(-1.053,1.104,.382),205.,.57,.92,(1.,.858,.722),(0.,.047,-.39)),
        ("Thin long cool sidelight",(1.179,.915,-.274),143.,.33,1.13,(.826,.927,1.),(.55,.069,-.49)),
        ("Pulley detail copper fill",(.863,.204,.203),21.2,.147,.26,(1.,.936,.819),(.785,.076,.01)),
        ("Raked weighted bar lift",(-.552,.522,-.913),51.8,.264,.343,(1.,.922,.799),(0.,.074,-1.09))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w*(.42 if a.view=="cinema" else 1.);o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="slot":pos,look,zoom=(1.306,.271,.167),(.832,.063,.008),.355
    elif a.view=="hem":pos,look,zoom=(.124,.427,-1.195),(.0,.085,-1.245),.268
    elif a.view=="rolled":pos,look,zoom=(.365,1.613,.166),(.0,.044,-.048),2.14
    elif a.view=="install":pos,look,zoom=(1.27,2.408,.021),(.0,.049,-.64),2.48
    elif a.view=="cinema":pos,look,zoom=(-.113,2.401,-.431),(.0,.051,-.645),2.24
    else:pos,look,zoom=(.444,2.691,-.301),(.0,.056,-.613),2.21
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
