"""H074 • Quiet Pitch original clip-on instrument tuning device.
Functional references only: D'Addario vibration pickup and articulated mount,
and TC Electronic independent note and pitch-error display.
https://www.daddario.com/en-gb/collections/instrument-tuners/products/micro-universal-tuner
https://www.tcelectronic.com/en/products/0713-AAF
True opposed grip pads, two independently lockable display pivots, spring and
physically recessed note display. No firmware, modes, timing or performance claim.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H074"
REFS=("https://www.daddario.com/en-gb/collections/instrument-tuners/products/micro-universal-tuner",
      "https://www.tcelectronic.com/en/products/0713-AAF")
JZ=12.37;TOEY=-17.35;TOEZ=7.69
LO=5.12;UP=6.12
DLY=4.43;DLZ=30.72
ANGLE=42.;SWIVEL=22.;ZC=55.61
DISPLAY="D_Actual_screen_frame_with_recessed_window"
FILTER="D_Independent_smoke_moss_clear_display_cover"
NOTE="D_Real_right_reading_active_note"
BAR="D_Actual_pitch_mark_active_segment"
SENSOR="True_round_integrated_inert_vibration_contact_pad"
LPAD="Fixed_lower_pad_around_real_piezo_contact"
UPAD="U_Upper_free_swivel_pad_soft_rubber_contact_surface"
FACE="D_Actual_Quiet_Pitch_tiny_face_brand"
EXPECTED=68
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
"O":"01110/10001/10001/10001/10001/10001/01110","Q":"01110/10001/10001/10001/10101/10010/01101","P":"11110/10001/10001/11110/10000/10000/10000",
"R":"11110/10001/10001/11110/10100/10010/10001","S":"01111/10000/10000/01110/00001/00001/11110",
"F":"11111/10000/10000/11110/10000/10000/10000","H":"10001/10001/10001/11111/10001/10001/10001",
"T":"11111/00100/00100/00100/00100/00100/00100","U":"10001/10001/10001/10001/10001/10001/01110",
"Y":"10001/10001/01010/00100/00100/00100/00100","V":"10001/10001/10001/10001/10001/01010/00100","W":"10001/10001/10001/10101/10101/11011/10001",
"+":"00000/00100/00100/11111/00100/00100/00000","-":"00000/00000/00000/11111/00000/00000/00000",
" ":"00000/00000/00000/00000/00000/00000/00000"}
LEG_F=(("QUIET PITCH",-13.22,39.31,.365),)
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","screen","clipped","profile","pickup","open","swivel","spring"),default="hero")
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









def axial(y,z,x):return x,y,z
def xy(x,y,z):return x,y,z
def yzpoly(c,n,pts,lo,hi,m):
    return geom(c,n,*blank(pts,flat(lo),flat(hi)),m,axial)
def xaxis(c,n,y,z,x0,x1,ro,ri,m):
    return disc(c,n,y,z,x0,x1,ro,ri,m,axial)

def clamp(c,m):
    cream,clay,deep,brass,pad,steel,green,amber,ink,blue,gloss,red=m
    lower=((-22.39,4.63),(-20.88,2.81),(-17.3,2.19),(-12.83,2.02),(-7.6,3.42),(-2.99,5.3),
           (5.0,7.19),(18.09,5.36),(21.92,6.39),(23.28,8.49),(21.91,10.19),(17.3,10.55),
           (5.13,11.52),(-3.17,9.59),(-9.82,6.44),(-15.4,4.79),(-18.88,4.66),(-21.12,4.68))
    upper=((-22.01,8.61),(-20.43,7.32),(-17.21,7.2),(-13.61,8.01),(-8.95,10.67),(-5.31,13.95),
           (-.93,17.41),(5.56,19.92),(16.94,23.11),(21.27,23.43),(23.38,22.33),(23.56,20.53),
           (22.01,18.98),(17.42,18.69),(6.24,15.48),(2.47,13.51),(-2.31,10.93),(-8.89,7.56),(-15.55,6.86),(-20.73,6.69))
    yzpoly(c,"Fixed_lower_actual_cinnamon_pincer_body",lower,-9.81,9.81,clay)
    yzpoly(c,"U_Upper_movable_cinnamon_pincer_body",upper,-9.81,9.81,clay)
    for x,n in ((-1.,"L"),(1.,"R")):
        a,b=sorted((x*7.45,x*10.19));xaxis(c,n+"_Actual_fixed_jaw_barrel_open_bore",0.,JZ,a,b,4.99,1.69,deep)
        a,b=sorted((x*3.06,x*7.11));xaxis(c,"U_"+n+"_Moving_jaw_hinge_recess",0.,JZ,a,b,5.12,1.67,deep)
        a,b=sorted((x*10.16,x*11.26));xaxis(c,n+"_External_round_copper_jaw_pivot_washer",0.,JZ,a,b,4.05,1.58,brass)
    xaxis(c,"One_actual_through_axle_for_both_opposed_jaws",0.,JZ,-11.34,11.34,1.58,0.,steel)
    # One 5.5-turn torsion spring and terminal stubs, not decorative cylinders.
    Q=[]
    for i in range(117):
        u=i/116;a=math.tau*5.5*u+.43
        Q.append((-2.63+5.26*u,3.76*math.cos(a),JZ+3.76*math.sin(a)))
    pipe(c,"Closed_true_helical_spring_inside_jaw_pivot",Q,.31,brass,False,(1.,0.,0.))
    pipe(c,"Fixed_spring_terminal_to_lower_jaw",[Q[0],(-2.66,5.71,11.26),(-2.83,8.55,10.1),(-2.91,10.43,10.)],
         .31,brass,True,(1.,0.,0.))
    pipe(c,"U_Moving_spring_terminal_to_upper_jaw",[Q[-1],(2.78,-5.07,11.15),(2.85,-7.12,9.74),(2.9,-9.16,8.51)],
         .31,brass,True,(1.,0.,0.))
    # Raised finger pads have real physically proud transverse anti-slip bead rows.
    for k in range(7):
        y=9.13+1.66*k
        rr(c,"Lower_rear_repeat_knurl_"+str(k),0.,y,7.88,.473,.377,5.19+.046*k,6.02+.046*k,pad)
        rr(c,"U_Upper_actual_thumb_rib_"+str(k),0.,y,7.81,.513,.395,20.45+.284*k,20.98+.284*k,pad)
    disc(c,"Fixed_stiff_piezo_sensor_metal_mount",0.,TOEY,3.45,4.57,5.5,2.64,brass,fn=None)
    # Pierced elastomer face plus a separate flush round vibration pickup contact.
    geom(c,LPAD,*skin((-8.67,8.67),[(0.,TOEY,3.26,3.26,3.20)],3.85,LO,(TOEY-4.38,TOEY+4.2),24),pad)
    disc(c,SENSOR,0.,TOEY,3.91,LO,3.243,0.,steel,fn=None)
    rr(c,UPAD,0.,TOEY,8.65,4.28,2.04,UP,7.62,pad)
    rr(c,"U_Upper_swivel_pad_support_yoke",0.,TOEY,8.48,3.42,1.31,7.48,8.92,deep)
    xaxis(c,"U_Upper_pad_independent_self_leveling_hinge_pin",TOEY,TOEZ,-9.81,9.81,1.06,0.,steel)
    for x,n in ((-1.,"L"),(1.,"R")):
        a,b=sorted((x*7.05,x*9.77))
        xaxis(c,"U_"+n+"_Upper_movable_pad_rolled_joint",TOEY,TOEZ,a,b,2.06,1.08,deep)


def swivel(c,m):
    cream,clay,deep,brass,pad,steel,green,amber,ink,blue,gloss,red=m
    rr(c,"U_Independent_clip_upper_arm_support_boss",0.,4.45,7.43,4.84,3.32,18.91,22.79,clay)
    disc(c,"U_Fixed_base_for_yaw_swivel",0.,DLY,21.56,25.41,5.04,2.71,deep,fn=None)
    disc(c,"U_Independent_vertical_axle_for_yaw_joint",0.,DLY,21.22,28.42,2.56,0.,steel,fn=None)
    disc(c,"Y_True_copper_swiveling_base_collar",0.,DLY,24.8,27.55,5.28,2.61,brass,fn=None)
    rr(c,"Y_Damped_center_block_below_pitch_axle",0.,DLY,5.39,3.78,2.1,26.14,30.08,deep)
    xaxis(c,"Y_Actual_pitch_adjustment_axle",DLY,DLZ,-8.88,8.88,1.76,0.,steel)
    xaxis(c,"Y_Recessed_open_hinge_knuckle",DLY,DLZ,-5.06,5.06,3.45,1.83,deep)
    for s,n in ((-1,"L"),(1,"R")):
        a,b=sorted((s*5.35,s*8.7))
        xaxis(c,"D_"+n+"_Real_pitch_rotating_clevis_ring",DLY,DLZ,a,b,3.72,1.82,clay)
        rr(c,"D_"+n+"_Display_shell_ears_attached_to_pitch_pivot",s*6.98,DLZ+3.72,1.69,5.03,1.67,
           DLY-2.26,DLY+3.21,clay,xz)
        a,b=sorted((s*8.59,s*9.12))
        xaxis(c,"Y_"+n+"_Small_outer_axle_washer",DLY,DLZ,a,b,2.79,1.74,brass)

NOTE_SPEC=("A",-3.77,55.22,1.384)
def bars(note):
    target=(-2 if note=="G" else 0)
    a=[];o=[]
    for k in range(-6,7):
        x=k*2.07;z=56.98+.057*x*x;w=.478;h=1.05+(.52 if k==0 else .0)+.032*abs(k)
        r=[(x-w,z-h),(x+w,z-h),(x+w,z+h),(x-w,z+h)]
        (a if k==target else o).append(r)
    return a,o

def display_state(c,n,main,secondary,low):
    _,x,y,d=NOTE_SPEC;write(c,NOTE,((n,x,y,d),),-5.065,-4.867,main)
    a,b=bars(n)
    combine(c,BAR,a,-5.068,-4.87,secondary)
    combine(c,"D_Multiple_subdued_unselected_pitch_ticks",b,-5.03,-4.86,low)

def body(c,m):
    cream,clay,deep,brass,pad,steel,green,amber,ink,blue,gloss,red=m
    geom(c,DISPLAY,*skin((-17.67,17.67),[(0.,51.62,14.84,9.79,2.49)],
         -7.64,-4.56,(37.12,62.12),30),clay,xz)
    geom(c,"D_Separate_antique_gold_screen_rebate",*skin((-15.05,15.05),[(0.,51.62,14.09,9.09,2.28)],
         -7.81,-5.78,(41.63,61.61),28),brass,xz)
    rr(c,FILTER,0.,51.62,14.05,9.04,2.21,-6.49,-5.63,gloss,xz)
    rr(c,"D_Dark_actual_display_screen_inner_card",0.,51.56,14.86,9.82,2.27,-4.887,-4.11,ink,xz)
    rr(c,"D_Rear_closed_case_panel",0.,49.69,17.47,12.46,4.01,5.33,7.89,cream,xz)
    rr(c,"D_Deep_friction_battery_door",0.,48.3,11.32,7.13,2.81,7.6,8.22,deep,xz)
    for j in range(4):
        rr(c,"D_Battery_door_finger_slide_rib_"+str(j),2.1*(j-1.5),44.31,.753,.422,.341,8.09,8.47,pad,xz)
    for s,n in ((-1,"L"),(1,"R")):
        rr(c,"D_"+n+"_Case_side_soft_charcoal_bumper",.02,50.42,6.14,11.28,3.93,15.81,17.61,deep,
           lambda y,z,x:(s*x,y,z))
        rr(c,"D_"+n+"_Shell_subtle_chamfer_line",0.,49.4,5.42,8.26,4.74,17.51,17.83,brass,
           lambda y,z,x:(s*x,y,z))
    rr(c,"D_Gold_tone_control_button_on_screen_case_shoulder",1.68,52.54,3.09,3.32,1.84,16.52,18.41,deep,
       lambda y,z,x:(x,y,z))
    rr(c,"D_Front_tiny_amber_status_prism",14.48,39.61,.64,.571,.42,-7.88,-7.54,amber,xz)
    display_state(c,"A",green,green,blue)
    write(c,FACE,LEG_F,-7.855,-7.59,cream)
    tri=[]
    for s in (-1.,1.):
        tri.append([(s*11.44,49.16),(s*12.76,50.21),(s*11.44,51.24)])
    combine(c,"D_Pair_of_actual_static_flat_sharp_polarity_arrows",tri,-5.073,-4.86,blue)

def materials():
    cream=mat("H074 brushed almond mineral shell",.487,(.421,.319,.225),.29)[0]
    clay=mat("H074 warm pale terra cotta composite clip",.508,(.343,.169,.115),.24)[0]
    deep=mat("H074 dark plum-gray molded shoulders",.568,(.084,.067,.076),.12)[0]
    brass=mat("H074 muted golden aged brass pivot trim",.383,(.51,.326,.159),.75)[0]
    pad=mat("H074 soft one-piece moss graphite rubber",.735,(.055,.076,.057),.01)[0]
    steel=mat("H074 neutral non-mirrored sensor and pins",.361,(.439,.424,.358),.71)[0]
    green,b=mat("H074 steady green lit note and centered pitch tick",.401,(.485,.765,.426))
    b.inputs["Emission Color"].default_value=(.486,.911,.331,1.);b.inputs["Emission Strength"].default_value=.49
    amber,b=mat("H074 mute orange out of center pitch or indicator",.414,(.792,.387,.115))
    b.inputs["Emission Color"].default_value=(.878,.372,.096,1.);b.inputs["Emission Strength"].default_value=.45
    ink=mat("H074 dark low luminance display plate",.623,(.031,.049,.044),.07)[0]
    blue=mat("H074 desaturated unlit moss display printing",.579,(.212,.314,.266),.07)[0]
    gloss,b=mat("H074 cool green very low tint optical cover",.16,(.735,.857,.768))
    b.inputs["Transmission Weight"].default_value=.91;b.inputs["IOR"].default_value=1.46
    red=mat("H074 warm red low luminance cue",.528,(.287,.12,.104))[0]
    return cream,clay,deep,brass,pad,steel,green,amber,ink,blue,gloss,red

def product(c,m):
    clamp(collection("01 • Resilient headstock clamp with actual pickup interface",c),m)
    swivel(collection("02 • Independent axis display yoke and jaw joint",c),m)
    body(collection("03 • Reader display optical, physical and finish elements",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H074 Quiet Pitch • original clip-on instrument tuning accessory",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original clip-on tuning instrument appearance. Actual clamp and display articulation checked; no performance claims."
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





def z_support(angle):
    t=math.radians(angle)
    return JZ-TOEY*math.sin(t)+(TOEZ-JZ)*math.cos(t)+(UP-TOEZ)
def moved_toe_y(angle):
    t=math.radians(angle)
    return TOEY*math.cos(t)+(TOEZ-JZ)*math.sin(t)
def hit(ray,n,p,d,L,k,target,epsilon):
    q=ray(n,p,d,L)
    if q is None:raise ValueError(n+" actual target surface missing")
    close(q[k],target,epsilon,n+" geometric witness")
def inspect_geometry(ray):
    down=(0.,0.,-1.);up=(0.,0.,1.);forward=(0.,1.,0.);mark=(0.,0.,-1.)
    if ray(LPAD,(.22,TOEY+.16,10.14),down,8.7) is not None:raise ValueError("plate covers the actual contact sensor")
    hit(ray,SENSOR,(.2,TOEY+.14,10.),down,8.1,2,LO,.017)
    hit(ray,LPAD,(5.23,TOEY+.14,10.),down,8.1,2,LO,.017)
    hit(ray,UPAD,(.2,TOEY+.14,5.49),up,7.43,2,UP,.014)
    for x,y in ((-.24,-18.58),(-4.9,-18.36),(4.91,-18.43)):
        lower=ray("Fixed_lower_actual_cinnamon_pincer_body",(x,y,12.),down,9.4)
        upper=ray("U_Upper_movable_cinnamon_pincer_body",(x,y,5.2),up,8.8)
        if lower is None or upper is None or lower[2]>=LO-.26 or upper[2]<=UP+.30:
            raise ValueError("both replaceable contact pads must stand genuinely proud of the inner shells")
    for n,s,y,z in (("L_Actual_fixed_jaw_barrel_open_bore",-1.,0.,JZ),
                    ("U_R_Moving_jaw_hinge_recess",1.,0.,JZ),
                    ("D_R_Real_pitch_rotating_clevis_ring",1.,DLY,DLZ),
                    ("Y_Recessed_open_hinge_knuckle",1.,DLY,DLZ)):
        if ray(n,(s*13.25,y+.12,z+.14),(-s,0.,0.),26.5) is not None:
            raise ValueError(n+" physically blocked axial bore")
    hit(ray,"One_actual_through_axle_for_both_opposed_jaws",(15.9,.13,JZ+.18),(-1.,0.,0.),25.,0,11.34,.018)
    hit(ray,"Y_Actual_pitch_adjustment_axle",(11.34,DLY+.1,DLZ+.19),(-1.,0.,0.),14.16,0,8.88,.023)
    hit(ray,"U_Independent_vertical_axle_for_yaw_joint",(.12,DLY+.13,32.41),down,11.56,2,28.42,.021)
    if ray("U_Fixed_base_for_yaw_swivel",(.13,DLY+.16,32.1),down,12.1) is not None:
        raise ValueError("false yaw bearing bore")
    if ray(DISPLAY,(.26,-11.77,51.78),forward,13.9) is not None:
        raise ValueError("main display window is printed instead of open")
    hit(ray,FILTER,(.28,-11.77,51.86),forward,13.9,1,-6.49,.015)
    hit(ray,"D_Dark_actual_display_screen_inner_card",(-8.55,-11.86,51.54),forward,13.9,1,-4.887,.019)
    for name,spec in ((NOTE,(NOTE_SPEC,)),(FACE,LEG_F)):
        for w,x,z,d0 in spec:
            for u,v,on in glyph(w,x,z,d0):
                if (ray(name,(u,-11.9,v),forward,13.51) is not None)!=on:
                    raise ValueError(name+" physically mirrored or missing")
    for k in range(-6,7):
        x=k*2.07;z=56.98+.057*x*x
        if (ray(BAR,(x,-11.44,z),forward,10.33) is not None)!=(k==0):
            raise ValueError("centered neutral A display shows the wrong LED pitch field")
    return {"true_clamp_face_gap_unloaded_mm":round(UP-LO,4),"actual_vibration_pickup_seat_level_mm":LO,
            "independent_axle_sets":[ "spring-jaw","upper-leveling-pad","display-pitch","display-yaw" ],
            "two_real_axes_behind_clear_screen":True,"display_default_visual_state":"A centered",
            "illustrative_headstock_thickness_at_demonstration_mm":round(z_support(ANGLE)-LO,5),
            "no_operational_tuning_or_timekeeping_claim":True}

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={DISPLAY:0,"D_Separate_antique_gold_screen_rebate":0,LPAD:0,"L_Actual_fixed_jaw_barrel_open_bore":0,
         "U_L_Moving_jaw_hinge_recess":0,"Y_Recessed_open_hinge_knuckle":0,"U_Fixed_base_for_yaw_swivel":0}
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
    coil=obs["Closed_true_helical_spring_inside_jaw_pivot"]
    xyz=[tuple(1000.*x for x in coil.matrix_world@v.co) for v in coil.data.vertices]
    r=[math.hypot(y,z-JZ) for x,y,z in xyz]
    if not 3.35<min(r)<3.54 or not 4.02<max(r)<4.18:raise ValueError("real spring wire did not maintain helix envelope")
    f["actual_inert_helix_coil_outer_radius_mm"]=round(max(r),4)
    return {"format":label,"passed":True,"parts":rows,"verified_clamp_geometry":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12)); k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or any("TEXCOORD_0" not in t["attributes"] for m in q["meshes"] for t in m["primitives"]):
            raise ValueError("individual mesh or UV lost")
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q["materials"]]
        if sum(x>.8 for x in trs)!=1:raise ValueError("separate front cover expected")
    print("H074 QA "+json.dumps(d),flush=True)


def turn(p,a,axis):
    t=Matrix.Translation(Vector(tuple(q/1000. for q in p)))
    return t@Matrix.Rotation(math.radians(a),4,axis)@t.inverted()

def stock(c):
    wood=mat("Photo only toasted chestnut instrument head",.512,(.244,.124,.054))[0]
    border=mat("Photo only contrasting dark binding line",.559,(.108,.078,.052))[0]
    nickel=mat("Photo only muted machine head metal",.353,(.517,.444,.32),.78)[0]
    z=z_support(ANGLE)
    p=[(-59.,-34.91),(-58.,-14.72),(-50.,-13.13),(-24.,-14.51),(-13.42,-17.72),
       (13.37,-17.72),(23.77,-15.05),(37.,-11.94),(63.,-14.02),
       (68.,-27.81),(63.,-41.5),(48.,-44.81),(15.,-43.7),(-21.,-40.11),(-43.,-36.81)]
    head=geom(c,"Photo only partial modern instrument headstock",*blank(p,flat(LO),flat(z)),wood)
    edge=[(x*1.003,-25.6+(y+25.6)*1.004) for x,y in p]
    geom(c,"Photo only underlying cherry binding on instrument",*blank(edge,flat(LO+.71),flat(LO+1.13)),border)
    for i,(x,y) in enumerate(((-18.6,-36.8),(8.55,-40.05),(34.65,-40.44))):
        disc(c,"Photo only post collar for schematic headstock "+str(i),x,y,z-.051,z+.78,3.84,1.19,nickel,fn=None)
        disc(c,"Photo only actuated instrument peg "+str(i),x,y,z-.03,z+3.83,1.15,0.,nickel,fn=None)
        pipe(c,"Photo only instrument string texture modeled in geometry "+str(i),((x,y,z+2.5),(x-8.7,y+3.9,z+2.51),
             (-61.,-30.8+2.04*i,z+2.72),(-81.,-27.4+2.12*i,z+2.79)),.163,nickel,False,(0.,0.,1.))
    return head,z

def witness_xy(clip_angle):
    if not 41.99<clip_angle<42.01:raise ValueError("photographed 42-degree clamping datum required")
    return ((UPAD,-4.9,-18.36),(UPAD,.27,-18.58),(UPAD,4.90,-18.43),
            (LPAD,-5.33,-18.29),(SENSOR,.22,-18.43),(LPAD,5.39,-18.32))

def photo_contact(sc,head,stock_top_mm,a):
    parts={o.name:o for o in sc.objects if o.type=="MESH" and not o.name.startswith("Photo only")}
    pad=parts[UPAD];pad_lowest_mm=min(1000.*(pad.matrix_world@v.co).z for v in pad.data.vertices)
    close(pad_lowest_mm,stock_top_mm,.006,"level floating top rubber reference")
    spans=[]
    for name,x,y in witness_xy(a):
        top=name==UPAD;z=stock_top_mm if top else LO;d=-1. if top else 1.
        oak=cast(head,(x,y,z-2.1*d),(0.,0.,d),4.4)
        rubber=cast(parts[name],(x,y,z+2.1*d),(0.,0.,-d),4.4)
        if oak is None or rubber is None:raise ValueError(name+" true two-mesh contact witness missing")
        close(oak[2],z,.015,"actual counterface on photographed wood")
        close(rubber[2],oak[2],.016,"actual pad or pickup against the photographed wood")
        spans.append(round(rubber[2]-oak[2],6))
    def tree(o):
        return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                    [tuple(p.vertices) for p in o.data.polygons],epsilon=0.)
    # An interior-only stock solid distinguishes surface contact from real penetration,
    # including the three allowed contact pieces: trim 30 microns off the two faces.
    shell=[head.matrix_world@v.co for v in head.data.vertices]
    for v in shell:v.z+=(-.00003 if 1000.*v.z>(LO+stock_top_mm)*.5 else .00003)
    inner=BVHTree.FromPolygons(shell,[tuple(p.vertices) for p in head.data.polygons],epsilon=0.)
    for name,o in parts.items():
        if inner.overlap(tree(o)) or any(.00003+LO/1000.<(o.matrix_world@v.co).z<stock_top_mm/1000.-.00003 and
                cast(head,tuple(q*1000. for q in (o.matrix_world@v.co)),(0.,0.,1.),stock_top_mm-LO+1.) is not None
                for v in o.data.vertices):
            raise ValueError(name+" intersects the real wood interior in the photo pose")
    return {"true_headstock_thickness_mm":round(stock_top_mm-LO,5),"both_body_and_pad_non_penetration":True,
            "six_independent_actual_material_contacts_mm":spans}

def pose(sc,c,view):
    if view not in ("clipped","open","pickup","swivel","spring"):return
    a=ANGLE if view=="clipped" else 52. if view in ("open","pickup","spring") else 0.
    M=turn((0.,0.,JZ),-a,"X")
    pitch=31. if view=="clipped" else 22. if view=="swivel" else 25.
    T=turn((0.,DLY,DLZ),pitch,"X")
    Y=turn((0.,DLY,25.8),SWIVEL if view=="swivel" else -11.6 if view=="clipped" else 0.,"Z")
    K=turn((0.,TOEY,TOEZ),a,"X")
    if view=="clipped":
        g=sc.objects[NOTE].data.materials[0];base=sc.objects["D_Multiple_subdued_unselected_pitch_ticks"].data.materials[0]
        warm=mat("Photo only orange direction cue",.404,(.80,.363,.091))[0]
        for n in (NOTE,BAR,"D_Multiple_subdued_unselected_pitch_ticks"):
            bpy.data.objects.remove(sc.objects[n],do_unlink=True)
        display_state(c,"G",g,warm,base)
        head,stock_top_mm=stock(c)
    if a:
        coil=sc.objects["Closed_true_helical_spring_inside_jaw_pivot"]
        inv=coil.matrix_world.inverted()
        for v in coil.data.vertices:
            x_m,y_m,z_m=coil.matrix_world@v.co
            w=max(0.,min(1.,(1000.*x_m+2.63)/5.26))
            t=math.radians(-a*w);C=math.cos(t);S=math.sin(t)
            dz_m=z_m-JZ/1000.
            v.co=inv@Vector((x_m,y_m*C-dz_m*S,JZ/1000.+y_m*S+dz_m*C))
        coil.data.update()
    for o in sc.objects:
        n=o.name
        if n.startswith("U_"):
            o.matrix_world=(M@K if n in (UPAD,"U_Upper_swivel_pad_support_yoke") else M)@o.matrix_world
        elif n.startswith("Y_"):o.matrix_world=M@Y@o.matrix_world
        elif n.startswith("D_"):o.matrix_world=M@Y@T@o.matrix_world
    if view=="clipped":
        bpy.context.view_layer.update()
        f=photo_contact(sc,head,stock_top_mm,a)
        print("H074 clip photo QA "+json.dumps(f),flush=True)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    c=collection("Photo only • tuning instrument at home",sc.collection);pose(sc,c,a.view)
    floor=mat("Photo only matte frosted quiet forest gray surface",.796,(.129,.165,.151))[0]
    coat_rect(c,"Photo only seamless neutral tabletop",-500.,500.,-505.,506.,-25.,1.84,floor,r=9.,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=8
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.01 if a.view in ("hero","profile","open") else .78))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.17
    sc.world=bpy.data.worlds.new("Photo only quiet desaturated room soft ambience");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.483,.528,.476,1.);bg.inputs["Strength"].default_value=.30
    for n,p,w,ws,hs,col,look in (
        ("Warm low window rakes the instrument clip",(-.081,-.104,.116),5.25,.071,.083,(1.,.845,.727),(0.,0.,.029)),
        ("A muted cooler edge distinguishes front cover",(.087,-.024,.074),2.7,.026,.059,(.815,.911,1.),(.003,.006,.036)),
        ("Small orange warm edge light from behind",(-.047,.061,.092),3.71,.044,.059,(1.,.884,.771),(0.,.013,.037)),
        ("Soft ambient fill avoids white LCD glare",(.012,-.071,.131),2.23,.084,.071,(.935,.948,.889),(0.,-.002,.025))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((.066,-.101,.078),(0.,.004,.03),.083),
           "screen":((-.006,-.11,.081),(0.,-.005,.049),.053),
           "clipped":((.098,-.122,.090),(0.,-.015,.030),.133),
           "profile":((.105,-.052,.065),(0.,.004,.031),.083),
           "pickup":((-.049,-.077,.056),(0.,-.014,.009),.056),
           "open":((.078,-.095,.093),(0.,.007,.032),.096),
           "swivel":((.093,-.113,.103),(0.,.007,.043),.076),
           "spring":((.019,-.082,.045),(0.,-.002,.014),.052)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0003
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
