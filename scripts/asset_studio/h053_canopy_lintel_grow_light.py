"""H053 • Canopy Lintel, original countertop two-zone plant grow luminaire.
Functional references (not reproductions and not electrical or growing instructions):
https://soltech.com/pages/compare
https://www.gelighting.com/led-grow-bulbs
Natural-white directional optical arrangement is illustrative, not a rated spectrum,
light output, PAR map or plant-growth result. All photographed lighting is scene-only.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin
from h048_root_ledger_wall_propagation_rack import leaf

ID="H053"
REFS=("https://soltech.com/pages/compare","https://www.gelighting.com/led-grow-bulbs")
LOWER="Open_top_fixed_elliptical_mast_outer_sleeve"
UPPER="Visible_telescoping_inner_mast_tube"
CLAMP="Slotted_olive_compression_collar"
BORE="Two_open_optics_in_aluminum_bar_carrier"
HEADS=((-80.,29.4,"L"),(80.,29.4,"R"))
ELEV=60.
EXPECTED=46
MOVING=(UPPER,BORE,"Fork_pivot_block","Shaped_matte_top_bar","Small_center_thermal_body","Bright_satin_bar_end_plate")

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","lit","optics","collar","raised"),default="hero")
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


def plate(c,n,p,a,b,m):
    o=solid(n,*blank(p,flat(a),flat(b)),m,c,(0.,0.))
    return o

def box(c,n,x,y,wx,wy,rr,a,b,m):
    return plate(c,n,rounded(x-wx,x+wx,y-wy,y+wy,rr),a,b,m)

def polar(c,n,pr,m,xy=(0.,0.),ell=1.,loop=False,seg=72,span=math.tau,phase=0.):
    v=[];f=[];u=[]
    slit=(loop and span<math.tau-1.e-8)
    ntheta=seg+1 if slit else seg
    for r,z in pr:
        for i in range(ntheta):
            t=phase+i*span/seg
            v.append((xy[0]+r*math.cos(t),xy[1]+r*ell*math.sin(t),z))
    for j in range(len(pr) if loop else len(pr)-1):
        a=j*ntheta;b=(j+1)%len(pr)*ntheta
        for i in range(seg):
            q=(i+1)%ntheta
            f.append((a+i,a+q,b+q,b+i));u.append(((i/seg,j/len(pr)),((i+1)/seg,j/len(pr)),
                              ((i+1)/seg,(j+1)/len(pr)),(i/seg,(j+1)/len(pr))))
    ends=[]
    if not loop:ends=[tuple(range(seg-1,-1,-1)),tuple(range((len(pr)-1)*seg,len(pr)*seg))]
    elif slit:ends=[tuple(j*ntheta for j in range(len(pr))),tuple(j*ntheta+seg for j in range(len(pr)-1,-1,-1))]
    for face in ends:
        f.append(face);u.append([(.5+(v[a][0]-xy[0])/137.,.5+(v[a][2] if slit else v[a][1]-xy[1])/580.) for a in face])
    o=solid(n,v,f,u,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4 and p.index<len(f)-len(ends)
    return o

def glyphs(c,n,points,a,b,m):
    vs=[];fs=[];uv=[]
    for x,y in points:
        v,f,u=blank(rounded(x-1.87,x+1.87,y-1.47,y+1.47,.38),flat(a),flat(b))
        k=len(vs);vs.extend(v);fs.extend(tuple(k+i for i in q) for q in f);uv.extend(u)
    return solid(n,vs,fs,uv,m,c,(0.,0.))

def materials():
    coat=mat("H053 muted tawny sand enamel",.43,(.323,.216,.152),.20)[0]
    wood=mat("H053 olive cork-rubber pot lands",.845,(.181,.132,.074))[0]
    dark=mat("H053 deep brown heavy alloy frame",.492,(.118,.093,.071),.53)[0]
    green=mat("H053 basil-olive tactile and bottom shade",.579,(.132,.164,.094),.16)[0]
    silver=mat("H053 low-glare sandblasted natural aluminum",.394,(.437,.381,.287),.70)[0]
    wire=mat("H053 matte charcoal power cable",.735,(.054,.048,.041))[0]
    lens,b=mat("H053 lightly textured seated molded optic",.121,(.965,.964,.923))
    b.inputs["IOR"].default_value=1.444;b.inputs["Transmission Weight"].default_value=.92
    white,b=mat("H053 warm white diode packages inactive",.373,(.65,.484,.238))
    b.inputs["Emission Color"].default_value=(1.,.855,.688,1.)
    red=mat("H053 muted coral secondary LED chips inactive",.375,(.407,.083,.027))[0]
    return coat,wood,dark,green,silver,wire,lens,white,red

def foot(c,m):
    coat,wood,dark,green,silver,wire,*_=m
    # Base body carries both 124 mm pot lands. Structural core, cosmetic skirt and
    # rubber feet are separate pieces, not arbitrary color partitions.
    box(c,"Weighted_dark_foot_chassis",0.,-15.5,167.,104.,25.,4.2,16.6,dark)
    box(c,"Tawny_sand_platform_cap",0.,-15.5,167.4,104.3,26.3,13.7,21.7,coat)
    for x,y,n in ((-127.,-91.,"LB"),(-127.,61.,"LF"),(127.,-91.,"RB"),(127.,61.,"RF")):
        polar(c,n+"_individual_rubber_isolator",((9.9,.0),(10.62,.71),(11.13,1.54),(11.13,5.18),
              (10.32,5.79),(9.39,6.11)),wire,(x,y),ell=.97)
    for x,n in ((-80.,"L"),(80.,"R")):
        polar(c,n+"_separate_cork_plant_support",((59.8,21.56),(62.3,21.73),(63.2,22.38),
                (63.1,23.75),(62.31,24.32),(59.48,24.53)),wood,(x,29.4))
    box(c,"Anchored_dark_post_socket",0.,-88.,23.6,20.6,8.2,20.77,24.63,dark)
    polar(c,"Gusseted_mast_socket_shoulder",((12.63,22.7),(17.11,23.7),(18.28,25.1),(17.52,30.13),
          (15.82,33.45),(13.46,38.55),(12.33,40.09),(8.06,40.09)),coat,(0.,-88.),ell=.92)
    box(c,"Inset_control_module_bezel",106.,-86.,20.2,8.21,4.92,20.88,23.57,green)
    polar(c,"Round_power_selector",((4.23,22.92),(4.99,23.17),(5.24,23.72),(5.22,24.52),
          (4.51,25.01),(3.92,25.19)),dark,(98.,-86.),ell=.97,seg=56)
    for i in range(3):
        polar(c,"Control_solid_interval_marker_"+str(i+1),((.63,23.3),(.82,23.49),(.77,23.73)),silver,
              (108.9+i*5.13,-86.),seg=30)
    # An attached low-profile straight-through strain-relief and whole renderable cable.
    g=((-46.,-116.8,10.43),(-46.,-121.62,10.01),(-45.63,-127.31,9.25),(-45.02,-132.72,7.52))
    pipe(c,"Fixed_grooved_strain_relief_sleeve",g,4.45,wire,False)
    pipe(c,"Captured_charcoal_power_lead",((g[-1]),(-42.31,-142.36,4.53),(-34.3,-154.46,2.93),
          (-19.32,-164.48,2.84),(.84,-169.28,2.83),(28.45,-170.22,2.82),(53.5,-172.36,2.82),
          (72.8,-176.93,2.82),(94.65,-188.91,2.82),(113.21,-206.9,2.82)),2.37,wire,False)

def column(c,m):
    coat,wood,dark,green,silver,wire,*_=m
    xy=(0.,-88.)
    polar(c,LOWER,((11.84,33.1),(12.28,34.67),(12.28,300.41),(12.15,307.66),
          (11.28,309.41),(9.13,309.41),(8.86,308.26),(8.86,35.11),(9.1,33.1)),
          coat,xy,ell=.92,loop=True)
    polar(c,UPPER,((8.12,219.2),(8.51,219.94),(8.57,222.5),(8.57,435.08),
          (8.41,442.7),(7.17,444.01),(5.6,444.01)),silver,xy,ell=.92)
    polar(c,CLAMP,((11.98,289.03),(13.48,289.47),(14.56,291.44),(14.56,310.82),
          (13.61,313.17),(11.85,313.71),(8.99,313.71),(8.7,312.74),(8.7,309.42),
          (12.43,308.74),(12.49,291.1),(11.98,290.57)),green,xy,ell=.92,loop=True,
          span=math.tau-.205,phase=math.pi*.5+.1025)
    box(c,"Mast_clamp_knob_with_metal_axis",0.,-72.92,6.19,4.58,2.19,297.3,304.66,dark)
    box(c,"Fork_pivot_block",0.,-87.11,18.62,13.32,7.05,435.32,453.83,dark)
    for sign,n in ((-1.,"L"),(1.,"R")):
        x=sign*12.23
        q=((x,-88.,445.4),(x,-82.,449.9),(x,-74.4,454.6),(x,-62.,461.32),
           (x,-45.03,466.51),(x,-28.92,467.68),(x,-10.8,467.96),(x,8.97,468.46),(x,19.97,468.46))
        pipe(c,n+"_raised_doubled_support_yoke",q,5.22,coat,False)

def head(c,m):
    coat,wood,dark,green,silver,wire,lens,white,red=m
    v,f,u=skin((-146.,0.,146.),((-80.,0.,34.,34.,34.),(80.,0.,34.,34.,34.)),
                448.91,454.92,(-49.1,49.1),steps=24)
    solid(BORE,[(x,y+29.4,z) for x,y,z in v],f,u,silver,c,(0.,0.))
    box(c,"Shaped_matte_top_bar",0.,29.4,145.64,48.82,10.22,464.3,474.3,coat)
    box(c,"Small_center_thermal_body",0.,29.4,36.68,43.1,8.34,454.31,465.25,dark)
    box(c,"Bright_satin_bar_end_plate",0.,29.4,145.87,48.99,10.9,473.99,476.68,green)
    for x,y,n in HEADS:
        polar(c,n+"_open_recessed_conical_optics_shroud",
              ((32.96,429.2),(35.04,429.2),(36.2,430.03),(36.81,431.71),
               (36.42,436.52),(33.7,444.63),(34.26,449.65),(34.32,454.32),
               (27.03,454.32),(27.07,450.34),(29.28,444.49),(31.11,439.83),
               (32.61,435.01),(33.07,431.65)),green,(x,y),loop=True)
        polar(c,n+"_physically_separate_lens_carrier_ring",
              ((28.06,438.29),(29.62,438.28),(30.33,439.2),(30.27,442.92),
               (29.9,444.13),(27.1,444.13),(26.39,442.98),(26.55,439.77)),
               silver,(x,y),loop=True)
        polar(c,n+"_seated_underside_optical_lens",
              ((3.25,441.64),(9.2,441.74),(19.3,441.98),(24.71,442.3),(26.64,442.82),
               (27.02,443.38),(26.57,444.82),(25.31,445.24),(14.6,445.33),(5.13,445.34)),
               lens,(x,y),seg=80)
        polar(c,n+"_dull_driver_and_thermal_underside_backplane",
              ((25.5,454.72),(29.02,457.47),(30.61,461.28),(30.62,464.51),
               (28.5,467.59),(25.5,468.01)),dark,(x,y))
        polar(c,n+"_board_behind_protective_plant_optics",((23.1,452.08),(25.41,452.13),
              (25.42,454.91),(24.17,455.24)),silver,(x,y))
        pts=[(x,y)]+[(x+12.5*math.cos(i*math.tau/6),y+12.5*math.sin(i*math.tau/6)) for i in range(6)]
        glyphs(c,n+"_seven_active_white_chips",pts,451.28,452.17,white)
        glyphs(c,n+"_paired_coral_chip_packages",[(x-18.15,y+.36),(x+18.15,y-.36)],451.31,452.17,red)
        # Readable real heat dissipation geometry divided across upper back.
        for j in range(2):
            box(c,n+"_short_separate_upper_thermal_fin_"+str(j+1),x,(-3.88,63.33)[j],
                41.8,2.07,1.35,476.5,480.31,dark)

def product(c,m):
    foot(collection("01 • Weighted countertop base, two supports and cable",c),m)
    column(collection("02 • Nested adjustable mast with real compression split",c),m)
    head(collection("03 • Recessed twin down optics and aluminum carrier",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H053 Canopy Lintel • indoor supplemental canopy fixture",sc.collection)
    c["references"]=list(REFS);c["scope"]="Passive unpowered visual asset. Designed for paired potted foliage; no spectrum or growth claim."
    product(c,materials());bpy.context.view_layer.update();verify("preflight")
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
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}; no photo light or plant belongs in asset")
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
            if n==BORE and len(bm.verts)-len(bm.edges)+len(bm.faces)!=-2:
                raise ValueError("two actual pierced underside apertures required")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    ph=[]
    for x,y,n in HEADS:
        offs=(x+.15,y+.28,417.)
        for nn,j in ((BORE,52.),(n+"_open_recessed_conical_optics_shroud",50.)):
            if cast(obs[nn],offs,(0.,0.,1.),j) is not None:
                raise ValueError("false lens opening or visor with blocked aperture")
        q=cast(obs[n+"_seated_underside_optical_lens"],offs,(0.,0.,1.),55.)
        if q is None:raise ValueError("no optically independent lens")
        close(q[2],441.64,.05,"actual optic recess")
        rim=cast(obs[n+"_open_recessed_conical_optics_shroud"],(x+34.,y,427.),(0.,0.,1.),14.)
        if rim is None:raise ValueError("real shade protection missing")
        close(rim[2],429.2,.06,"actual glare visor mouth")
        test=cast(obs[n+"_seven_active_white_chips"],offs,(0.,0.,1.),65.)
        if test is None:raise ValueError("missing optical source chip behind lens")
        close(test[2],451.28,.04,"actual LED recess relative to visor")
        pad=cast(obs[n+"_separate_cork_plant_support"],(x+.12,y+.17,31.),(0.,0.,-1.),15.)
        if pad is None or pad[2]<24.4:raise ValueError("real pot pad must be centered under optic")
        ph.append((n,round(q[2]-rim[2],3),round(test[2]-rim[2],3)))
    for z in (248.,283.,301.):
        a=cast(obs[LOWER],(.12,-88.,z),(1.,0.,0.),20.)
        b=cast(obs[UPPER],(10.4,-88.,z),(-1.,0.,0.),19.)
        if a is None or b is None or not .23<a[0]-b[0]<.35:raise ValueError("telescoping contact is not a real nested running fit")
    if cast(obs[LOWER],(.26,-88.24,336.),(0.,0.,-1.),305.) is not None:
        raise ValueError("fixed column must have a real open bore")
    n=obs[UPPER];bottom=1000.*min((n.matrix_world@v.co).z for v in n.data.vertices)
    close(bottom,219.2,.035,"actual telescoping inner sleeve travel datum")
    c=obs[CLAMP];p=cast(c,(0.,-61.,301.),(0.,-1.,0.),18.)
    if p is not None:raise ValueError("pinch collar split is not truly open")
    return {"format":label,"passed":True,"parts":rows,"optical_recess_and_LED_depth_mm":ph,
            "visual_raise_travel_mm":ELEV,"overlap_after_raise_mm":round(309.41-bottom-ELEV,3),
            "covers_two_independent_centered_pot_lands":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in mats]
        if sum(x>.9 for x in trs)!=1 or len(q.get("meshes",[]))!=EXPECTED:
            raise ValueError("GLB mesh count and seated optical material")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        if "KHR_lights_punctual" in q.get("extensionsUsed",[]):raise ValueError("scene-only photometric demo must not ship")
        d["glb_optics_and_asset_only"]=True
    print("H053 QA "+json.dumps(d),flush=True)

def plant(c,x,y,n,tall,paint):
    pot,_=mat("Photo only • "+n+" subdued pottery",.73,paint)
    soil,_=mat("Photo only • "+n+" black-brown planting medium",.902,(.104,.072,.052))
    stalk,_=mat("Photo only • "+n+" green stalk",.622,(.124,.197,.078))
    foliage,_=mat("Photo only • "+n+" deep fresh greens",.494,(.118,.244,.089) if tall else (.138,.265,.089))
    veins,_=mat("Photo only • "+n+" reflected leaf veins",.584,(.202,.308,.113))
    polar(c,"Photo only "+n+" open pottery shell",((36.4,24.54),(42.2,27.87),(47.8,46.2),
          (53.34,97.7),(54.85,116.32),(54.,118.2),(50.5,118.43),(49.12,116.21),
          (48.32,98.1),(42.59,48.08),(36.3,32.57)),pot,(x,y))
    polar(c,"Photo only "+n+" freestanding soil",((35.41,33.1),(43.59,66.42),(47.58,96.81),
          (48.54,108.12),(46.65,109.83),(39.13,110.32)),soil,(x,y))
    s=1. if tall else .81
    def f(b):return (x+b[0],y+b[1],109.+b[2]*s)
    trunk=[f(p) for p in ((-2.6,3.01,0.),(-4.19,4.83,18.1),(-6.13,5.98,47.43),
             (-4.46,6.81,72.14),(2.92,5.62,104.55),(4.72,2.01,121.18))]
    pipe(c,"Photo only "+n+" young plant trunk",trunk,1.87,stalk,False)
    pp=((1,(-36.09, -8.45,37.34),12.74),(1,(26.22,-21.67,47.55),13.3),
        (2,(-48.31,16.11,64.52),14.32),(2,(44.32,22.87,66.42),13.76),
        (3,(-39.4,-12.37,104.63),14.25),(4,(43.1,5.53,122.48),14.04),
        (4,(24.13,-39.6,139.15),13.34),(5,(-11.1,29.18,141.58),11.39))
    for i,(k,end,w) in enumerate(pp):
        a=trunk[k];m=f(end);b=tuple(.67*x+.33*y for x,y in zip(a,m))
        pipe(c,f"Photo only {n} leaf petiole {i}",[a,b],.91,stalk,False)
        leaf(c,f"Photo only {n} leaf {i}",b,m,w,foliage,veins)

def stage(sc,view):
    c=collection("Photo only • tabletop shadow and two growth witnesses",sc.collection)
    dark,_=mat("Photo only • cool slate green wall",.817,(.094,.125,.125))
    desk,_=mat("Photo only • low-key walnut counter",.819,(.152,.125,.104))
    coat_rect(c,"Photo only ambient wall",-900.,900.,-566.,-536.,-40.,820.,dark,r=9.2,ed=0.)
    coat_rect(c,"Photo only oak counter",-936.,936.,-671.,636.,-25.,-.17,desk,r=9.2,ed=0.)
    if view in ("lit","raised"):
        plant(c,-80.,29.4,"bay",True,(.132,.209,.203))
        plant(c,80.,29.4,"basil",False,(.243,.117,.077))

def moving(n):
    return n in MOVING or any(n.startswith(k) for k in ("L_raised","R_raised","L_open","R_open",
        "L_physically","R_physically","L_seated","R_seated","L_dull","R_dull","L_board","R_board",
        "L_seven","R_seven","L_paired","R_paired","L_short","R_short"))

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    z=0.
    if a.view=="raised":
        z=ELEV/1000.
        dx=Matrix.Translation(Vector((0.,0.,z)))
        for o in sc.objects:
            if o.type=="MESH" and moving(o.name):o.matrix_world=dx@o.matrix_world
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    on=a.view in ("lit","raised")
    if on:
        for x,y,n in HEADS:
            bpy.ops.object.light_add(type="SPOT",location=(x*.001,y*.001,.4288+z))
            l=bpy.context.object;l.name="Photo only • "+n+" visual leaf-zone lamp sample"
            l.data.color=(1.,.90,.752);l.data.energy=7.13;l.data.shadow_soft_size=.016
            l.data.spot_size=math.radians(44.);l.data.spot_blend=.43
            aim(l,(x*.001,y*.001,.14))
        diode=bpy.data.materials.get("H053 warm white diode packages inactive")
        if diode is not None:
            bs=diode.node_tree.nodes.get("Principled BSDF");bs.inputs["Emission Strength"].default_value=.95
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.96 if a.view in ("optics","collar") else 1.09))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.22
    sc.world=bpy.data.worlds.new("Photo only • blue-gray soft window fill");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.46,.543,.582,1.)
    bg.inputs["Strength"].default_value=.25 if on else .34
    for label,p,w,ws,hs,col,look in (
        ("Directional warm bar and foot",(-.321,.328,.557),16.3,.184,.335,(1.,.896,.784),(0.,.0,.245)),
        ("Cool grazing key",(.31,.185,.476),8.22,.107,.333,(.813,.909,1.),(.0,0.,.22)),
        ("Thin brass rim light",(-.068,-.267,.552),9.8,.126,.384,(1.,.893,.756),(0.,-.015,.276)),
        ("Plant-optics underside reflector",(.096,.074,.193),4.58,.178,.094,(1.,.947,.879),(0.,.034,.444))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w*(.39 if on else 1.);o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="optics":pos,look,zoom=(.048,.269,.235),(0.,.022,.444),.357
    elif a.view=="collar":pos,look,zoom=(.079,.075,.333),(0.,-.086,.296),.143
    elif a.view=="raised":pos,look,zoom=(.166,.666,.456),(0.,-.014,.275),.609
    elif a.view=="lit":pos,look,zoom=(-.132,.63,.393),(0.,-.013,.245),.565
    else:pos,look,zoom=(.254,.672,.469),(.0,-.027,.238),.614
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
