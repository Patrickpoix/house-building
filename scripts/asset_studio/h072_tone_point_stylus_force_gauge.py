"""H072 • Tone Point, original dedicated turntable stylus-force gauge.
Functional references only: Ortofon DS-3 and Pro-Ject Measure it E. The
stance, offset loading pan, cavity and flexure are original visual geometry.
https://ortofon.com/products/ds-3-digital-stylus-pressure-gauge
https://www.project-audio.com/en/product/measure-it-e/
A low representative record-height stylus target and inert display states.
Neither certification nor a real scale reading. Cartridge is scenery only.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h009_city_stroller import pipe
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H072"
REFS=("https://ortofon.com/products/ds-3-digital-stylus-pressure-gauge",
      "https://www.project-audio.com/en/product/measure-it-e/")
PX=-58.65;PY=1.14
TZ=1.90;RIM=2.04
PAN="Ultra_low_stylus_stage_with_physically_pierced_target"
DIMPLE="Independent_black_stylus_contact_surface_and_dimple"
THROAT="Left_case_wall_with_true_flexure_link_passage"
TONGUE="Continuous_stepped_contact_leaf_under_stylus_stage"
FACE="Rounded_raised_top_case_with_three_real_control_openings"
WINDOW="Independent_low_tint_LCD_window"
BASE="Main_lower_cover_with_actual_battery_compartment_opening"
DOOR="Independent_removable_battery_door"
DIGITS="Independent_current_LCD_shape_graphics"
DARKS="Physically_separate_dark_inactive_LCD_segments"
INK="Normal_reading_Tone_Point_and_two_control_legends"
TIPS="Photo only measured stylus tip"
SCROLL="0.00"
EXPECTED=52
FONT={
"1":"00100/01100/00100/00100/00100/00100/01110","2":"01110/10001/00001/00010/00100/01000/11111",
"Z":"11111/00001/00010/00100/01000/10000/11111",
"3":"11110/00001/00001/01110/00001/00001/11110","4":"00010/00110/01010/10010/11111/00010/00010",
"A":"01110/10001/10001/11111/10001/10001/10001","B":"11110/10001/10001/11110/10001/10001/11110",
"C":"01111/10000/10000/10000/10000/10000/01111","D":"11110/10001/10001/10001/10001/10001/11110",
"E":"11111/10000/10000/11110/10000/10000/11111","G":"01111/10000/10000/10111/10001/10001/01111",
"I":"11111/00100/00100/00100/00100/00100/11111","L":"10000/10000/10000/10000/10000/10000/11111",
"F":"11111/10000/10000/11110/10000/10000/10000","H":"10001/10001/10001/11111/10001/10001/10001",
"K":"10001/10010/10100/11000/10100/10010/10001","M":"10001/11011/10101/10101/10001/10001/10001","N":"10001/11001/10101/10011/10001/10001/10001",
"O":"01110/10001/10001/10001/10001/10001/01110","P":"11110/10001/10001/11110/10000/10000/10000",
"R":"11110/10001/10001/11110/10100/10010/10001","S":"01111/10000/10000/01110/00001/00001/11110",
"F":"11111/10000/10000/11110/10000/10000/10000","H":"10001/10001/10001/11111/10001/10001/10001",
"T":"11111/00100/00100/00100/00100/00100/00100","U":"10001/10001/10001/10001/10001/10001/01110",
"Y":"10001/10001/01010/00100/00100/00100/00100","V":"10001/10001/10001/10001/10001/01010/00100","W":"10001/10001/10001/10101/10101/11011/10001",
"+":"00000/00100/00100/11111/00100/00100/00000","-":"00000/00000/00000/11111/00000/00000/00000",
" ":"00000/00000/00000/00000/00000/00000/00000"}
FS=(("TONE POINT",-25.4,15.34,.687),("ZERO",-31.85,-9.06,.489),("MODE",26.36,-9.06,.489))
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","readout","contact","platter","cutaway","underside"),default="hero")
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




def xz(x,z,y):return x,y,z
def rev(x,z,y):return -x,y,z
def geom(c,n,v,f,uv,m,fn=None):
    return solid(n,v if fn is None else [fn(*p) for p in v],f,uv,m,c,(0.,0.))
def rr(c,n,x,z,w,h,r,a,b,m,fn=None):
    return geom(c,n,*blank(rounded(x-w,x+w,z-h,z+h,r),flat(a),flat(b)),m,fn)
def disc(c,n,x,z,a,b,ra,ri,m,fn=xz):
    d=annulus(x,z,ra,ri,a,b,n=88) if ri else blank(circle(x,z,ra,88),flat(a),flat(b))
    return geom(c,n,*d,m,fn)
def glyph(word,x,z,d):
    for i,ch in enumerate(word):
        for j,row in enumerate(FONT[ch].split("/")):
            for k,v in enumerate(row):
                yield x+(6*i+k)*d,z-j*d,v=="1"
def combine(c,n,polys,a,b,m,fn=xz):
    v=[];f=[];u=[]
    for q in polys:
        w,g,h=blank(q,flat(a),flat(b));s=len(v)
        v.extend(w);f.extend(tuple(s+i for i in Q) for Q in g);u.extend(h)
    return geom(c,n,v,f,u,m,fn)
def write(c,n,items,a,b,m,fn=xz):
    tiles=[]
    for word,x,z,d in items:
        for u,v,bits in glyph(word,x,z,d):
            if bits:
                e=d*.454;tiles.append([(u-e,v-e),(u+e,v-e),(u+e,v+e),(u-e,v+e)])
    return combine(c,n,tiles,a,b,m,fn)








def shell(c,m):
    beige,bronze,deep,foil,text,screen,ink,plum,metal,clear,light=m
    geom(c,BASE,*skin((-38.75,43.87),[(15.18,.2,11.84,8.41,3.03)],
         1.86,2.92,(-17.51,17.68),24),deep)
    for k,(x,y) in enumerate(((-32.8,-12.77),(34.8,-12.77),(-32.8,12.83),(34.8,12.83))):
        disc(c,"Low_profile_firm_coplanar_rubber_foot_"+str(k),x,y,.0,1.96,4.12,0.,ink,fn=None)
        disc(c,"Thin_copper_on_low_platter_foot_"+str(k),x,y,1.58,2.41,4.32,3.02,bronze,fn=None)
    rr(c,"Warm_mineral_front_case_brow",-.27,6.95,45.21,4.43,3.09,-18.84,-16.43,beige,xz)
    rr(c,"Warm_mineral_rear_case_brow",-.45,6.95,45.31,4.43,3.09,16.51,18.89,beige,xz)
    rr(c,"Rounded_dark_end_cap_right_of_readout",.12,7.29,17.91,4.61,2.18,43.18,46.18,deep,
       lambda y,z,x:(x,y,z))
    rr(c,"Cool_bronze_side_Tone_Point_hairline",-.2,8.49,16.92,.362,.28,46.1,46.38,bronze,
       lambda y,z,x:(x,y,z))
    geom(c,THROAT,*skin((-17.11,17.32),[(.78,1.87,7.88,1.227,.569)],
         -44.85,-42.83,(.49,11.59),28),deep,lambda y,z,x:(x,y,z))
    holes=((-27.35,.6,5.77,4.24,1.87),(2.08,.57,17.59,7.94,2.64),(31.81,.6,5.77,4.24,1.87))
    geom(c,FACE,*skin((-46.1,-18.55,23.04,46.1),holes,11.22,13.05,(-18.81,18.81),28),beige)
    rr(c,"Shallow_machined_saturation_panel_under_display",2.08,.57,18.52,8.8,3.33,8.47,9.18,deep)
    rr(c,"Flexure_internal_D stamped_sensor_rear_anchor",-19.25,.76,5.26,8.5,1.62,2.76,3.72,deep)
    for x in (-21.75,-17.1):
        disc(c,"Anchored_leaf_retaining_screw_"+str(x),x,.87,4.23,4.88,1.52,0.,bronze,fn=None)
    rr(c,"Elastomer_travel_stop_below_projecting_leaf",-40.64,-.19,1.33,5.07,.9,1.03,1.62,deep)
    geom(c,"Actual_rounded_battery_well_inset_reveal",*skin((2.88,27.51),[(15.18,.2,11.38,7.94,2.57)],
         2.81,4.01,(-8.41,8.67),22),deep)
    rr(c,"Actually_recessed_separate_battery_bay_ceiling",15.18,.2,11.37,7.92,2.56,7.74,8.39,deep)
    for t,x in enumerate((9.17,21.19)):
        disc(c,"Independent_coin_cell_insulator_ring_"+str(t),x,.25,3.03,7.78,5.35,4.49,plum,fn=None)
        disc(c,"Broad_recessed_battery_terminal_"+str(t),x,.25,7.32,7.84,4.07,0.,bronze,fn=None)
    rr(c,DOOR,15.18,.2,11.67,8.18,2.9,1.73,2.5,beige)
    for i in range(5):
        rr(c,"Battery_door_finger_tread_"+str(i),15.1+1.33*(i-2),5.1,.322,1.46,.277,1.55,1.77,deep)
    for s,x in ((-1,4.81),(1,25.54)):
        rr(c,"Battery_door_captive_rail_"+str(s),x,.67,1.28,5.62,.87,2.41,2.84,deep)

def target(c,m):
    beige,bronze,deep,foil,text,screen,ink,plum,metal,clear,light=m
    geom(c,PAN,*skin((-68.4,-42.66),[(PX,PY,2.264,2.264,2.236)],1.28,RIM,(-8.59,10.41),30),foil)
    q=((-49.4,.75),(-45.0,.75),(-42.83,.82),(-38.83,2.87),(-36.5,3.26),(-18.24,3.26),
       (-18.24,4.24),(-36.88,4.24),(-39.18,3.81),(-43.0,1.31),(-45.0,1.31),(-49.4,1.31))
    geom(c,TONGUE,*blank(q,flat(-5.83),flat(7.34)),metal,xz)
    # The cup's upper outer edge is 2.04, but its flat stylus landing is
    # 1.90 mm above the contact plane of the four untouched feet.
    rows=((2.248,1.29),(2.248,1.98),(2.184,2.04),(1.337,2.04),(1.075,2.01),
          (.746,1.958),(.421,TZ))
    v=[];f=[];u=[];N=112
    for r,z in rows:
        for k in range(N):
            a=math.tau*k/N;v.append((PX+r*math.cos(a),PY+r*math.sin(a),z))
    for j in range(len(rows)-1):
        a=j*N;b=a+N
        for i in range(N):
            q=(i+1)%N;f.append((a+i,a+q,b+q,b+i))
            u.append(((i/N,j/7),((i+1)/N,j/7),((i+1)/N,(j+1)/7),(i/N,(j+1)/7)))
    for j in (0,len(rows)-1):
        a=j*N;q=tuple(range(a,a+N));q=q[::-1] if j==0 else q
        f.append(q);u.append(tuple((.5+(v[i][0]-PX)/4.5,.5+(v[i][1]-PY)/4.5) for i in q))
    geom(c,DIMPLE,v,f,u,ink)
    for z in (-4.9,7.18):
        disc(c,"Low_stage_recessed_joint_rivet_"+str(z),-45.81,z,1.21,2.09,.81,0.,bronze,fn=None)
    ring=[]
    for i in (0,1,2,3):
        a=math.tau*i/4
        ring.append([(PX+u*math.cos(a)-v*math.sin(a),PY+u*math.sin(a)+v*math.cos(a)) for u,v in
                      ((2.65,-.132),(3.99,-.132),(3.99,.132),(2.65,.132))])
    combine(c,"Four_tiny_dark_alignment_ticks_around_actual_dimple",ring,2.02,2.082,deep,fn=None)

SEG={"0":(0,1,2,4,5,6),"1":(2,5),"8":(0,1,2,3,4,5,6)}
GX=1.68;GY=.6
def lcd_shapes(word):
    a=[];b=[];t=[]
    for ch,dx in zip(word,(-8.18,-2.65,.1,4.33)):
        x=GX+dx
        if ch==".":
            y=GY-2.79;a.append(circle(x,y,.448,24));t.append((x,y,True));continue
        for k in range(7):
            u=x+(0.,-1.51,1.51,0.,-1.51,1.51,0.)[k]
            y=GY+(2.93,1.485,1.485,0.,-1.485,-1.485,-2.93)[k]
            if k in (0,3,6):poly=((-1.39,0.),(-1.09,.282),(1.09,.282),(1.39,0.),(1.09,-.282),(-1.09,-.282))
            else:poly=((0.,-1.19),(.259,-.89),(.259,.89),(0.,1.19),(-.259,.89),(-.259,-.89))
            lit=k in SEG[ch];(a if lit else b).append([(u+dx,y+dy) for dx,dy in poly]);t.append((u,y,lit))
    return a,b,t

def screen(c,n,m1,m0):
    a,b,_=lcd_shapes(n)
    combine(c,DIGITS,a,10.014,10.312,m1,fn=None)
    combine(c,DARKS,b,10.014,10.254,m0,fn=None)

def controls(c,m):
    beige,bronze,deep,foil,text,lcd,ink,plum,metal,clear,light=m
    geom(c,"Independent_open_dark_bronze_bevel_LCD_frame",*skin((-15.54,19.79),[(2.08,.57,16.28,6.85,2.47)],
         11.78,13.39,(-7.43,8.57),24),bronze)
    rr(c,WINDOW,2.08,.57,16.21,6.78,2.40,11.72,12.09,clear)
    rr(c,"Muted_olive_LCD_card_under_throw_shadow",2.08,.57,16.8,7.35,2.34,9.17,10.017,lcd)
    screen(c,SCROLL,light,deep)
    # A real lower-case unit mark inside the display.
    g=(((12.0,-1.98),(13.64,-1.98),(13.64,-.44),(12.0,-.44)),
       ((12.26,-2.56),(13.64,-2.56),(13.64,-2.35),(12.26,-2.35)),
       ((13.39,-2.45),(13.64,-2.45),(13.64,-.33),(13.39,-.33)))
    # Join the glyph as a single edge silhouette with an actual small through opening.
    geom(c,"Inert_normal_reading_gram_unit_ring",*skin((12.03,13.66),
         [(12.79,-1.16,.308,.448,.173)],10.052,10.317,(-1.91,-.381),16),light)
    combine(c,"Gram_unit_curved_descender",[g[1],((13.398,-2.34),(13.66,-2.34),(13.66,-1.92),(13.398,-1.92))],
            10.049,10.308,light,fn=None)
    for x,n in ((-27.35,"ZERO"),(31.81,"MODE")):
        geom(c,n+"_true_recessed_control_gasket",*skin((x-5.72,x+5.72),[(x,.6,4.9,3.4,1.64)],
             11.13,13.36,(-3.61,4.81),24),deep)
        rr(c,n+"_Opaque_interchangeable_tactile_key",x,.6,4.74,3.24,1.48,10.86,13.67,plum)
    write(c,INK,FS,13.003,13.243,text,fn=None)

def materials():
    beige=mat("H072 cinnamon oatmeal satin enamel",.488,(.399,.271,.179),.22)[0]
    bronze=mat("H072 warm patinated edge detailing",.384,(.465,.256,.126),.74)[0]
    deep=mat("H072 warm grey plum underbody and LCD inactive",.548,(.085,.061,.068),.16)[0]
    foil=mat("H072 brushed champagne nonmagnetic-looking pan",.393,(.609,.473,.319),.68)[0]
    text=mat("H072 charcoal offset contact and crisp case lettering",.621,(.077,.054,.044),.14)[0]
    lcd=mat("H072 dusk olive dark LCD card",.571,(.096,.145,.108),.10)[0]
    ink=mat("H072 low glare graphite dimple and soft rubber feet",.696,(.034,.04,.033),.08)[0]
    plum=mat("H072 burned clay-tinted rubber accent buttons",.522,(.283,.117,.095),.09)[0]
    metal=mat("H072 warm grey small flexure slots",.363,(.451,.402,.329),.74)[0]
    clear,b=mat("H072 very low gray-green LCD window tint",.151,(.733,.836,.744))
    b.inputs["Transmission Weight"].default_value=.92;b.inputs["IOR"].default_value=1.45
    light,b=mat("H072 readable cream-green literal display segments",.401,(.616,.813,.532))
    b.inputs["Emission Color"].default_value=(.432,.78,.412,1.);b.inputs["Emission Strength"].default_value=.22
    return beige,bronze,deep,foil,text,lcd,ink,plum,metal,clear,light

def product(c,m):
    shell(collection("01 • Raise asymmetrical face with recessed battery and base",c),m)
    target(collection("02 • Separate ultra-low stepped pan and center stylus dimple",c),m)
    controls(collection("03 • Genuine window, inert LCD and button wells",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H072 Tone Point • original stylus contact gauge",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original stylus force gauge visual asset. Actual geometry checked with a fictional cartridge; no measurement accuracy or calibration claims."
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





def hit(ray,n,p,d,lim,axis,expected,tol,why):
    q=ray(n,p,d,lim)
    if q is None:raise ValueError(n+" "+why+" target surface missed")
    close(q[axis],expected,tol,n+" "+why)
    return q






def inspect_geometry(ray):
    down=(0.,0.,-1.);left=(1.,0.,0.)
    p=(PX+.13,PY+.119)
    hit(ray,DIMPLE,(*p,8.93),down,11.4,2,TZ,.012,"bearing place at illustrative record height above real feet")
    hit(ray,DIMPLE,(PX+1.79,PY+.119,8.93),down,11.4,2,RIM,.012,"surrounding chamfer retaining locator ridge")
    hit(ray,PAN,(PX-4.58,PY+.16,7.8),down,7.72,2,RIM,.018,"separate outer low platform supporting locator")
    if ray(PAN,(*p,6.58),down,6.58) is not None:raise ValueError("engraved dimple actually painted solid")
    if ray(THROAT,(-49.67,.84,1.45),left,10.23) is not None:raise ValueError("left leaf opening not genuinely pierced")
    hit(ray,THROAT,(-49.67,.85,4.81),left,9.40,0,-44.85,.022,"closed side-wall control next to passage")
    for x,z in ((-45.66,1.31),(-24.14,4.24)):
        hit(ray,TONGUE,(x,.49,8.65),down,11.71,2,z,.016,"real lever connects low tray across housing")
    for x,y in ((2.08,.57),(-27.35,.6),(31.81,.6)):
        if ray(FACE,(x+.24,y+.21,19.01),down,9.76) is not None:raise ValueError("actual LCD/control hole missing")
    hit(ray,WINDOW,(2.2,.73,18.8),down,12.0,2,12.09,.027,"separate recessed optical cover")
    for n,x in (("ZERO",-27.35),("MODE",31.81)):
        hit(ray,n+"_Opaque_interchangeable_tactile_key",(x+.29,.76,20.16),down,9.1,2,13.67,.029,"real separate control cap")
    for i in range(4):
        x=-32.8 if i%2==0 else 34.8;y=-12.77 if i<2 else 12.83
        hit(ray,"Low_profile_firm_coplanar_rubber_foot_"+str(i),(x+.22,y+.21,-3.62),(0.,0.,1.),8.41,2,0.,.017,"real plane contact by foot")
    if ray(BASE,(15.32,.58,-1.89),(0.,0.,1.),7.26) is not None:raise ValueError("battery hatch is faux")
    hit(ray,DOOR,(15.32,.58,-2.2),(0.,0.,1.),7.18,2,1.73,.023,"physically independent door at underside")
    for x,y,on in lcd_shapes(SCROLL)[2]:
        if (ray(DIGITS,(x,y,16.,),down,8.) is not None)!=on:raise ValueError("inert reset display does not read 0.00")
    for word,x,y,d in FS:
        for u,v,on in glyph(word,x,y,d):
            if (ray(INK,(u,v,16.98),down,7.65) is not None)!=on:raise ValueError("actual top legends not correct")
    return {"specialized_offset_stylus_platform":True,"real_dimple_contact_z_mm":TZ,"physical_platter_foot_plane_z_mm":0.,
            "physical_tracking_leaf_through_real_wall_slot":True,"four_separate_support_feet":4,
            "open_independent_battery_door":True,"display_idle_inert_text":"0.00 g"}

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={FACE:-4,BASE:0,THROAT:0,PAN:0,"Independent_open_dark_bronze_bevel_LCD_frame":0}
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
            if n in req and e!=req[n]:raise ValueError(n+" actual opening count")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    f=inspect_geometry(lambda n,p,d,L:cast(obs[n],p,d,L))
    return {"format":label,"passed":True,"parts":rows,"verified_gauge_geometry":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));z,k=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or k!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(f.read(z))
        if len(q.get("meshes",[]))!=EXPECTED or any("TEXCOORD_0" not in t["attributes"] for m in q["meshes"] for t in m["primitives"]):
            raise ValueError("asset exports lost individual parts or UVs")
    print("H072 QA "+json.dumps(d),flush=True)


def prop_tip(c,m):
    v=[];f=[];u=[];K=40
    for r,z in ((.024,TZ),(.095,TZ+.485),(.156,TZ+1.07),(.141,TZ+1.39)):
        v.extend((PX+r*math.cos(i*math.tau/K),PY+r*math.sin(i*math.tau/K),z) for i in range(K))
    for k in range(3):
        for i in range(K):
            a=k*K;b=(k+1)*K;j=(i+1)%K
            f.append((a+i,a+j,b+j,b+i));u.append(((i/K,k/4),((i+1)/K,k/4),((i+1)/K,(k+1)/4),(i/K,(k+1)/4)))
    for j in (0,3):
        a=j*K;p=tuple(range(a,a+K));p=p[::-1] if j==0 else p
        f.append(p);u.append(tuple((.5+(v[i][0]-PX)/.33,.5+(v[i][1]-PY)/.33) for i in p))
    return geom(c,TIPS,v,f,u,m)

def witness(sc,c,view):
    if view=="underside":
        objs=[o for o in sc.objects if o.type=="MESH"]
        M=Matrix.Rotation(math.pi,4,"X")
        k=min((M@o.matrix_world@v.co).z for o in objs for v in o.data.vertices)
        M=Matrix.Translation(Vector((0.,0.,.00015-k)))@M
        for o in objs:o.matrix_world=M@o.matrix_world
    if view=="cutaway":
        M=Matrix.Translation(Vector((.004,.014,.024)))
        for o in sc.objects:
            if o.name in {FACE,WINDOW,INK,DIGITS,DARKS} or o.name.startswith(("ZERO_","MODE_",
                  "Independent_open_dark_bronze_bevel_LCD_frame","Inert_normal_reading_gram_unit",
                  "Gram_unit_curved_descender","Muted_olive_LCD_card")):o.matrix_world=M@o.matrix_world
    if view not in ("contact","platter"):return
    m0=sc.objects[DARKS].data.materials[0];m1=sc.objects[DIGITS].data.materials[0]
    bpy.data.objects.remove(sc.objects[DIGITS],do_unlink=True);bpy.data.objects.remove(sc.objects[DARKS],do_unlink=True)
    screen(c,"1.80",m1,m0)
    platter=mat("Photo only bare platter mineral black deck",.746,(.067,.088,.081))[0]
    ring=mat("Photo only quiet turned platter shoulder",.451,(.237,.208,.174),.62)[0]
    cart=mat("Photo only fictional pale plum cartridge with no trademarks",.468,(.308,.159,.145),.30)[0]
    m=mat("Photo only narrow bronze cantilever and stylus tip",.324,(.488,.336,.184),.73)[0]
    arm=mat("Photo only muted bronze tonearm",.35,(.49,.363,.253),.68)[0]
    disc(c,"Photo only bare turntable platter with no vinyl",-86.,-48.,-18.9,.0,148.,0.,platter,fn=None)
    disc(c,"Photo only slim machined lower layer of platter",-86.,-48.,-17.71,-14.86,149.5,146.7,ring,fn=None)
    rr(c,"Photo only neutral turntable plinth",-106.,-43.,164.,145.,15.8,-29.5,-18.8,arm)
    rr(c,"Photo only stylus cartridge separate lower housing",PX-1.92,PY+8.66,7.7,6.28,2.12,5.32,11.92,cart)
    rr(c,"Photo only slender rounded tonearm pickup headshell",PX-2.89,PY+13.7,8.79,10.42,3.58,11.42,15.27,arm)
    for x in (-3.7,3.7):
        disc(c,"Photo only cartridge mounting fastener "+str(x),PX+x,PY+15.05,15.18,15.68,1.11,0.,m,fn=None)
    rr(c,"Photo only small cantilever support near cartridge mouth",PX-.72,PY+4.87,1.75,1.21,.91,4.48,6.45,m)
    pipe(c,"Photo only illustrative brass stylus cantilever",((PX-.52,PY+5.1,5.1),(PX-.36,PY+3.45,4.65),
         (PX-.11,PY+1.97,4.06),(PX,PY,3.24)),.305,m,False,(1.,0.,0.))
    tip=prop_tip(c,m)
    pipe(c,"Photo only receding tonearm arc",((PX-2.72,PY+20.38,13.42),(PX-6.81,PY+33.5,13.68),
         (PX-16.79,PY+58.2,14.41),(PX-29.91,PY+82.53,15.83),(PX-45.42,PY+99.81,18.95)),
         2.88,arm,True,(0.,0.,1.))
    bpy.context.view_layer.update()
    f=cast(sc.objects[DIMPLE],(PX,PY,6.82),(0.,0.,-1.),9.1)
    if f is None:raise ValueError("photo witness tip missing real dimple")
    q=min(1000.*(tip.matrix_world@v.co).z for v in tip.data.vertices)
    close(q,f[2],.006,"actual photo stylus physical seating")
    for x,y,on in lcd_shapes("1.80")[2]:
        if (cast(sc.objects[DIGITS],(x,y,17.),(0.,0.,-1.),10.) is not None)!=on:raise ValueError("fictional photo numbers")

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    c=collection("Photo only • fumed tonearm listening corner",sc.collection)
    witness(sc,c,a.view)
    floor=mat("Photo only storm desaturated olive tabletop",.803,(.128,.152,.132))[0]
    z=-30. if a.view in ("platter","contact") else -.14
    coat_rect(c,"Photo only continuous tabletop with no horizon seam",-595.,595.,-589.,548.,z-24.,z,floor,r=12.6,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=8
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.76 if a.view in ("contact","readout") else .68))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.19
    sc.world=bpy.data.worlds.new("Photo only barely warm listening-room ambient");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.485,.509,.469,1.);bg.inputs["Strength"].default_value=.29
    for n,p,w,ws,hs,col,look in (
        ("Biscuit window side key for the stylus edge",(-.119,-.138,.128),8.6,.086,.112,(1.,.857,.724),(-.025,.004,.007)),
        ("Cool rectangle crossfill on embossed letters",(.087,-.060,.082),3.6,.042,.064,(.809,.912,1.),(.004,.0,.009)),
        ("Warm shoulder stripe behind the low pan",(-.078,.078,.107),5.1,.071,.077,(1.,.864,.781),(-.018,.002,.013)),
        ("Low reflectance overhead shade",(.016,-.113,.153),3.3,.126,.114,(.904,.948,.901),(-.013,.009,.016))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((.051,-.146,.126),(-.011,0.,.006),.153),
           "readout":((.019,-.056,.129),(-.004,.002,.01),.113),
           "contact":((-.083,-.082,.060),(-.048,.001,.006),.083),
           "platter":((.051,-.165,.165),(-.028,.007,.007),.199),
           "cutaway":((.043,-.119,.141),(-.014,.003,.018),.157),
           "underside":((.047,.053,.126),(-.011,0.,.008),.135)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
