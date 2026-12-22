"""H068 • Stillfield original terrestrial digital TV set-top receiver.
References to function only: Manhattan T4 (ANT/HDMI/USB setup) and Mediasonic
Homeworx HW250STB (external tuner and visual channel ID), not a reproduction:
https://manhattan-tv.com/freeview/manhattan-t4-tv-box
https://mediasonicstore.com/products/digital-tv-converter-box-atsc-digital-converter-box-with-tv-tuner-tv-recording-usb-multimedia-function-hdmi-output-by-mediasonic-homeworx-hw250stb
Actual rear RF/HDMI/USB/power openings, applied case seams, a separate inset IR
window and receiver package, independently rendered selected channel geometry.
No powered function, encoded broadcast or electrical-interoperability claim.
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
from h038_loam_room_thermostat import skin

ID="H068"
REFS=("https://manhattan-tv.com/freeview/manhattan-t4-tv-box",
      "https://mediasonicstore.com/products/digital-tv-converter-box-atsc-digital-converter-box-with-tv-tuner-tv-recording-usb-multimedia-function-hdmi-output-by-mediasonic-homeworx-hw250stb")
FRONT="Bottom_shell_front_actual_optics_and_three_control_apertures"
REAR="Actual_pierced_rear_panel_for_five_editable_built_in_jacks"
BASE="True_seven_slot_radiant_bottom_chamber_floor"
CAP="Single_warm_minimal_rounded_satin_sediment_lid"
WINDOW="Actual_independent_smoke_amber_recessed_front_channel_window"
IR="Independent_near_black_plum_remote_receiver_IR_window"
RECV="Individual_inert_IR_receiver_package_behind_filter"
DIGITS="Separate_channel_segment_polygons_displaying_07_point_2"
INK_F="Normal_reading_front_model_mark_and_controls"
INK_R="Normal_reading_RF_HDMI_USB_and_DC_rear_labels"
RF=((-66.15,"ANT_IN"),(-45.82,"RF_OUT"))
HDMI=-14.37;USB=21.8;DC=59.96;PZ=16.73
IRX=-59.9;CHX=-13.21;CHZ=18.12
BUTTONS=((42.25,"power"),(58.0,"minus"),(73.15,"plus"))
BVENT=(-58.,-39.,-20.,-1.,18.,37.,56.)
CHAN="07.2"
EXPECTED=89
FONT={
"A":"01110/10001/10001/11111/10001/10001/10001","B":"11110/10001/10001/11110/10001/10001/11110",
"C":"01111/10000/10000/10000/10000/10000/01111","D":"11110/10001/10001/10001/10001/10001/11110",
"E":"11111/10000/10000/11110/10000/10000/11111","G":"01111/10000/10000/10111/10001/10001/01111",
"I":"11111/00100/00100/00100/00100/00100/11111","L":"10000/10000/10000/10000/10000/10000/11111",
"K":"10001/10010/10100/11000/10100/10010/10001","M":"10001/11011/10101/10101/10001/10001/10001","N":"10001/11001/10101/10011/10001/10001/10001",
"O":"01110/10001/10001/10001/10001/10001/01110","P":"11110/10001/10001/11110/10000/10000/10000",
"R":"11110/10001/10001/11110/10100/10010/10001","S":"01111/10000/10000/01110/00001/00001/11110",
"F":"11111/10000/10000/11110/10000/10000/10000","H":"10001/10001/10001/11111/10001/10001/10001",
"T":"11111/00100/00100/00100/00100/00100/00100","U":"10001/10001/10001/10001/10001/10001/01110",
"V":"10001/10001/10001/10001/10001/01010/00100","W":"10001/10001/10001/10101/10101/11011/10001",
"+":"00000/00100/00100/11111/00100/00100/00000","-":"00000/00000/00000/11111/00000/00000/00000",
" ":"00000/00000/00000/00000/00000/00000/00000"}
FS=(("DIGITAL TV",-77.25,24.5,.43),("STILLFIELD",18.29,25.05,.87),
    ("IR",-65.65,8.22,.389),("P",40.92,8.22,.42),("-",56.85,8.22,.47),("+",72.05,8.22,.47))
RS=(("ANT IN",55.41,27.02,.517),("RF OUT",35.2,27.02,.505),
    ("HDMI",7.56,25.72,.637),("USB",-27.23,25.72,.571),("DC",-63.93,25.72,.565))
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","front","channel","rear","connected","underbody","ir"),default="hero")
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


def loft(c,n,layers,m):
    pts=[];fs=[];uv=[]
    for x,y,r,z in layers:
        p=rounded(-x,x,-y,y,r);pts.extend((a,b,z) for a,b in p)
    N=len(p);L=len(layers)
    def face(q,t):fs.append(tuple(q));uv.append(tuple(t))
    for j in range(L-1):
        a=j*N;b=(j+1)*N
        for i in range(N):
            k=(i+1)%N;u=i/N;v=(i+1)/N
            zz0=layers[j][3]/16.;zz1=layers[j+1][3]/16.
            face((a+i,a+k,b+k,b+i),((u,zz0),(v,zz0),(v,zz1),(u,zz1)))
    for j in (0,L-1):
        q=list(range(j*N,(j+1)*N))
        if j==0:q.reverse()
        face(q,[(.5+pts[i][0]/181.,.5+pts[i][1]/115.) for i in q])
    return geom(c,n,pts,fs,uv,m)

def chassis(c,m):
    light,body,trim,base,ink,ivory,amber,oldglass,irglass,steel,copper,pin,olive=m
    loft(c,CAP,((88.78,56.05,12.4,27.38),(89.15,56.33,12.75,28.05),
               (89.52,56.55,13.02,29.24),(89.28,56.3,12.92,30.59),
               (88.40,55.42,12.22,31.51),(87.62,54.64,11.47,31.88)),light)
    loft(c,"Independent_warm_top_lid_gasket_shadow_reveal",((88.17,55.62,12.33,26.3),(88.17,55.62,12.33,27.61)),ink)
    for s,n in ((-1,"L"),(1,"R")):
        rr(c,n+"_Independent_thick_taper_side_bumper",0.,15.38,54.1,11.91,8.08,83.99,89.42,body,
           lambda y,z,x:(s*x,y,z))
        rr(c,n+"_Thin_warm_raised_side_trim_catches_raked_light",0.,20.48,49.5,.983,.714,89.24,89.56,trim,
           lambda y,z,x:(s*x,y,z))
    geom(c,BASE,*skin((-87.,-48.5,-29.5,-10.5,8.5,27.5,46.5,87.),
          [(x,0.,1.91,3.5,1.62) for x in BVENT],4.44,6.40,(-6.53,6.61),24),base,lambda x,y,z:(x,y*8.1,z))
    for k,(x,y) in enumerate(((-64.,-37.),(64.,-37.),(-64.,38.),(64.,38.))):
        disc(c,"Soft_bottom_cup_foot_"+str(k),x,y,.0,4.72,6.91,0.,ink,fn=None)
        disc(c,"Separate_foot_fastener_external_ring_"+str(k),x,y,4.31,6.52,7.16,3.48,trim,fn=None)
    rr(c,"Inert_visible_board_floor_above_open_intake",-.29,1.66,74.1,40.85,4.16,9.57,10.99,olive)
    rr(c,"Irradiator_case_shield_inside_main_chamber",-.17,4.52,53.41,29.29,3.08,12.37,14.72,body)
    front=[(IRX,16.72,10.56,3.42,2.26),(CHX,CHZ,19.94,6.02,2.94)]
    front.extend((x,16.62,4.36 if n=="power" else 3.43,4.28 if n=="power" else 3.42,
                  2.1 if n=="power" else 2.0) for x,n in BUTTONS)
    geom(c,FRONT,*skin((-85.73,-39.85,17.5,50.1,65.5,85.73),front,-56.67,-53.19,(6.16,27.47),22),body,xz)
    ports=[(x,PZ,5.24,5.24,5.19) for x,n in RF]
    ports.extend(((HDMI,PZ,8.46,3.77,1.82),(USB,PZ,7.64,4.47,1.73),(DC,PZ,4.81,4.81,4.76)))
    geom(c,REAR,*skin((-85.39,-55.98,-30.,3.73,41.2,85.39),ports,53.12,56.28,(6.08,27.48),24),body,xz)

def keyed(x,z,k):
    return [(x+k*a,z+k*b) for a,b in ((-7.03,-.78),(-5.24,-2.35),(5.24,-2.35),(7.03,-.78),
                                      (7.03,2.34),(6.69,2.48),(-6.69,2.48),(-7.03,2.34))]
def hollow(c,n,outer,inner,a,b,m):
    J=len(outer);vv=[(x,y,z) for y in (a,b) for loop in (outer,inner) for x,z in loop];ff=[];tu=[]
    assert J==len(inner)
    for i in range(J):
        j=(i+1)%J
        for q in ((i,j,J+j,J+i),(2*J+i,3*J+i,3*J+j,2*J+j),
                  (i,2*J+i,2*J+j,j),(J+i,J+j,3*J+j,3*J+i)):
            ff.append(q);tu.append(((i/J,.11),(j/J,.11),(j/J,.93),(i/J,.93)))
    return geom(c,n,vv,ff,tu,m)
def hdmi_sleeve(c,n,a,b,inner,outer,m):
    return hollow(c,n,keyed(HDMI,PZ,outer),keyed(HDMI,PZ,inner),a,b,m)

def helix(c,n,x,z,y,m):
    steps=504; sides=10;p=.79375;v=[];t=[];u=[]
    for i in range(steps+1):
        f=i/steps;a=f*math.tau*6.;w=math.sin(a);q=math.cos(a)
        tight=min(1.,.37+i/18.,.37+(steps-i)/18.)
        for j in range(sides):
            b=j*math.tau/sides
            r=4.538+tight*(.31*math.cos(b)+.124)
            v.append((x+r*q,y+6.*p*f+.205*tight*math.sin(b),z+r*w))
    for i in range(steps):
        for j in range(sides):
            k=(j+1)%sides;g=i*sides
            t.append((g+j,g+k,g+sides+k,g+sides+j))
            u.append(((j/sides,i/steps),((j+1)/sides,i/steps),((j+1)/sides,(i+1)/steps),(j/sides,(i+1)/steps)))
    t.extend((tuple(reversed(range(sides))),tuple(range(steps*sides,(steps+1)*sides))))
    u.extend(tuple((.5+.5*math.cos(j*math.tau/sides),.5+.5*math.sin(j*math.tau/sides)) for j in Order)
             for Order in (list(reversed(range(sides))),list(range(sides))))
    return geom(c,n,v,t,u,m)

def jacks(c,m):
    light,body,trim,base,ink,ivory,amber,oldglass,irglass,steel,copper,pin,olive=m
    for x,n in RF:
        disc(c,n+"_warm_hex_like_flange_mount",x,PZ,55.33,57.13,6.18,4.46,copper)
        disc(c,n+"_open_axial_coax_jack_bore_with_ground_wall",x,PZ,51.94,62.75,4.64,3.58,steel)
        helix(c,n+"_one_continuous_real_machined_6_turn_outer_thread",x,PZ,57.48,steel)
        disc(c,n+"_inset_dielectric_ring_no_fake_black_cap",x,PZ,51.55,61.19,3.58,1.33,ivory)
        disc(c,n+"_deep_physically_bored_center_socket",x,PZ,52.63,62.01,1.32,.57,pin)
        disc(c,n+"_inert_blind_back_of_coax",x,PZ,51.10,51.62,3.56,0.,ink)
    hdmi_sleeve(c,"HDMI_keyed_true_blank_side_around_connector_tongue",51.87,56.72,1.0,1.117,steel)
    rr(c,"HDMI_independent_off_center_contact_tongue",HDMI,PZ+.23,5.38,.568,.247,50.41,55.28,ink,xz)
    rr(c,"HDMI_connector_well_blind_inner_termination",HDMI,PZ,7.78,2.62,.81,50.06,50.65,base,xz)
    for i in range(19):
        j=i if i<10 else i-10
        x=HDMI+(j-(4.5 if i<10 else 4.0))*.995
        z=PZ+(.822 if i<10 else -.361)
        rr(c,"HDMI_visible_half_embedded_contact_"+str(i).zfill(2),x,z,.219,.073,.049,51.72,54.87,pin,xz)
    geom(c,"USB_open_metal_socket_surround",*skin((USB-7.65,USB+7.65),
          [(USB,PZ,6.154,2.34,.37)],51.29,56.47,(PZ-3.18,PZ+3.18),24),steel,xz)
    rr(c,"USB_independent_dark_mount_at_actual_depth",USB,PZ,6.12,2.29,.31,50.43,51.01,ink,xz)
    rr(c,"USB_smoked_olive_tongue_leaves_room_underneath",USB,PZ+.74,5.66,.55,.38,50.91,55.34,olive,xz)
    for i,x in enumerate((USB-3.5,USB-1.16,USB+1.16,USB+3.5)):
        rr(c,"USB_pad_"+str(i),x,PZ+.181,.42,.082,.055,52.07,54.89,pin,xz)
    disc(c,"DC_dark_bored_socket_main_mount",DC,PZ,50.85,56.53,4.83,2.81,ink)
    disc(c,"DC_empty_annular_gold_wall_in_socket",DC,PZ,51.45,56.29,2.81,2.63,copper)
    disc(c,"DC_independent_low_voltage_center_pin",DC,PZ,51.38,55.06,.73,0.,pin)
    disc(c,"DC_blind_connector_bottom",DC,PZ,50.92,51.46,2.81,0.,ink)
    for x,n in ((-80.51,"R"),(80.51,"L")):
        disc(c,n+"_Rear_retainer_tiny_recessed_screw_head",x,13.08,56.11,56.66,1.83,0.,steel)
        rr(c,n+"_Dark_recessed_screw_drive",x,13.08,1.2,.167,.13,56.61,56.74,ink,xz)
    write(c,INK_R,RS,56.21,56.41,ivory,rev)


SEG={"0":(0,1,2,4,5,6),"1":(2,5),"2":(0,2,3,4,6),"3":(0,2,3,5,6),
     "4":(1,2,3,5),"5":(0,1,3,5,6),"6":(0,1,3,4,5,6),
     "7":(0,2,5),"8":(0,1,2,3,4,5,6),"9":(0,1,2,3,5,6)}
def seg_xy(cx,cz,k):
    dz=(3.69,1.885,1.885,0.,-1.885,-1.885,-3.69)[k]
    dx=(0.,-2.13,2.13,0.,-2.13,2.13,0.)[k]
    x=cx+dx;z=cz+dz
    if k in (0,3,6):
        q=((-1.98,0.),(-1.51,-.351),(1.51,-.351),(1.98,0.),(1.51,.351),(-1.51,.351))
    else:
        q=((0.,-1.63),(.36,-1.22),(.36,1.22),(0.,1.63),(-.36,1.22),(-.36,-1.22))
    return [(x+i,z+j) for i,j in q]

def display_shape(word):
    assert len(word)==4 and word[2]=="."
    on=[];off=[];tests=[]
    for a,dx in zip(word,(-11.46,-4.66,.0,6.53)):
        if a==".":
            x=CHX-.1;z=CHZ-3.49
            on.append(circle(x,z,.52,24));tests.append((x,z,True));continue
        c=CHX+dx
        for k in range(7):
            q=seg_xy(c,CHZ,k);b=k in SEG[a]
            (on if b else off).append(q)
            tests.append((sum(x for x,_ in q)/len(q),sum(z for _,z in q)/len(q),b))
    return on,off,tests
def channel(c,word,lit,unlit):
    a,b,p=display_shape(word)
    combine(c,DIGITS,a,-53.55,-53.28,lit)
    combine(c,"Dark_unselected_channel_display_segment_body",b,-53.45,-53.19,unlit)

def front(c,m):
    light,body,trim,base,ink,ivory,amber,oldglass,irglass,steel,copper,pin,olive=m
    rr(c,WINDOW,CHX,CHZ,19.74,5.82,2.78,-55.49,-54.33,oldglass,xz)
    rr(c,"True_deep_matte_channel_segment_backing",CHX,CHZ,18.33,5.43,2.55,-53.30,-52.25,ink,xz)
    channel(c,CHAN,amber,body)
    write(c,"Small_channel_identity_stencil_inside_front_hood",(("CH",1.21,18.84,.349),),
          -53.47,-53.28,ivory)
    rr(c,IR,IRX,16.72,10.31,3.24,2.14,-55.73,-54.60,irglass,xz)
    rr(c,"Light_withholding_rear_IR_receiver_shade",IRX,16.72,9.09,3.18,2.07,-50.91,-49.72,ink,xz)
    rr(c,RECV,IRX,16.72,3.42,2.34,1.09,-52.64,-50.74,base,xz)
    disc(c,"Actual_smoked_IR_receiver_eye_in_recess",IRX,16.72,-53.35,-52.2,1.76,0.,irglass)
    for x,n in BUTTONS:
        s=1. if n=="power" else .8
        geom(c,n+"_Real_button_clearance_guide",*skin((x-4.19*s,x+4.19*s),
             [(x,16.62,3.25*s,3.19*s,1.65*s)],-57.02,-53.04,(16.62-4.04*s,16.62+4.04*s),20),ink,xz)
        rr(c,n+"_Independent_tactile_face_button",x,16.62,3.1*s,3.06*s,1.48*s,-57.8,-52.27,trim,xz)
    disc(c,"One_separate_tiny_status_indicator_below_label",28.64,16.57,-57.01,-56.51,.589,0.,amber)
    write(c,INK_F,FS,-56.85,-56.62,ivory)
    for k,x in enumerate((-38.1,-35.83,-33.55)):
        rr(c,"Unlit_original_RF_status_icon_bar_"+str(k),x,25.23+.47*k,.41,.92+.47*k,.27,-56.85,-56.6,trim,xz)

def materials():
    light=mat("H068 toasted oatmeal satin mineral exterior",.52,(.395,.29,.204),.26)[0]
    body=mat("H068 warm dusk shadow graphite frame",.427,(.101,.082,.070),.53)[0]
    trim=mat("H068 muted tan copper trim and touch controls",.371,(.442,.277,.151),.7)[0]
    base=mat("H068 mineral plum black chamber underside",.615,(.072,.053,.063),.17)[0]
    ink=mat("H068 warm black seam and recessed baffle",.639,(.036,.028,.025),.08)[0]
    ivory=mat("H068 quiet sand type and coax dielectric",.5,(.725,.584,.366),.06)[0]
    amber,ab=mat("H068 amber seven-segment detail",.348,(.713,.27,.044))
    ab.inputs["Emission Color"].default_value=(1.,.396,.067,1.);ab.inputs["Emission Strength"].default_value=2.9
    oldglass,b=mat("H068 smoke honey-red channel display cover",.217,(.648,.481,.329),.03)
    b.inputs["Transmission Weight"].default_value=.90;b.inputs["IOR"].default_value=1.47
    irglass,b=mat("H068 aubergine red-black infrared filter",.254,(.155,.057,.056),.15)
    b.inputs["Transmission Weight"].default_value=.82;b.inputs["IOR"].default_value=1.48
    steel=mat("H068 lightly nickel-plated edges",.291,(.51,.502,.461),.79)[0]
    copper=mat("H068 soft aged bronze connector hardware",.38,(.459,.303,.173),.76)[0]
    pin=mat("H068 plated tiny gold fingers",.24,(.712,.535,.24),.84)[0]
    olive=mat("H068 muted moss inert board/USB",.515,(.096,.154,.094),.18)[0]
    return light,body,trim,base,ink,ivory,amber,oldglass,irglass,steel,copper,pin,olive

def product(c,m):
    chassis(collection("01 • Tapered cap, real chamber base, feet and pierced chassis",c),m)
    front(collection("02 • Real set-top channel window, IR receiver and three controls",c),m)
    jacks(collection("03 • Separate TV antenna reception and output interfaces",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H068 Stillfield • original standalone terrestrial TV receiver",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original digital terrestrial TV receiver appearance. Actual opening geometry and inert display witness only; no power or signal claims."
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
    out=(0.,1.,0.);back=(0.,-1.,0.);up=(0.,0.,1.)
    for k,x in enumerate(BVENT):
        if ray(BASE,(x+.39,-5.18,1.87),up,5.8) is not None:
            raise ValueError("one of seven air entry slots is a painted mark")
        hit(ray,BASE,(x+3.19,-5.18,1.87),up,5.8,2,4.44,.016,"solid neighbor to intake slot")
        hit(ray,"Inert_visible_board_floor_above_open_intake",(x+.39,-5.18,1.87),up,14.8,2,9.57,.019,"separate board above open intake")
    for x,n in RF:
        for key,dx in ((REAR,.49),(n+"_open_axial_coax_jack_bore_with_ground_wall",2.9),
                       (n+"_deep_physically_bored_center_socket",.384)):
            if ray(key,(x+dx,69.23,PZ+.14),back,16.8) is not None:
                raise ValueError(n+" actual coax hole obstructed at "+key)
        hit(ray,n+"_inert_blind_back_of_coax",(x+.22,68.44,PZ+.12),back,19.2,1,51.62,.024,"deep antenna receptacle stop")
        for j in range(1,6):
            tag=n+"_one_continuous_real_machined_6_turn_outer_thread"
            y=57.48+.79375*j
            en=ray(tag,(x+8.51,y,PZ+.025),(-1.,0.,0.),5.05)
            if en is None or not 4.76<en[0]-x<5.1:raise ValueError(n+" missing 0.79375 pitch on actual helical ridge")
            if ray(tag,(x+8.51,y+.79375*.5,PZ+.025),(-1.,0.,0.),5.05) is not None:
                raise ValueError(n+" no clear valley between actual helices")
    for key,x,z in ((REAR,HDMI-.21,PZ-.99),("HDMI_keyed_true_blank_side_around_connector_tongue",HDMI+.13,PZ-1.3),
                    (REAR,USB+.17,PZ-1.18),("USB_open_metal_socket_surround",USB+.17,PZ-1.18),
                    (REAR,DC+.18,PZ+.19),("DC_empty_annular_gold_wall_in_socket",DC+1.71,PZ+.17)):
        if ray(key,(x,63.21,z),back,9.7) is not None:
            raise ValueError(key+" real interface fascia opening missing")
    k="HDMI_keyed_true_blank_side_around_connector_tongue"
    hit(ray,k,(HDMI+6.3,60.9,PZ-1.97),back,7.17,1,56.72,.03,"lower asymmetric keyed edge")
    if ray(k,(HDMI+6.3,60.9,PZ+1.37),back,7.17) is not None:
        raise ValueError("HDMI key shape is not directional")
    for j in range(19):
        z=PZ+(.822 if j<10 else -.361)
        x=HDMI+((j-4.5) if j<10 else (j-10-4.0))*.995
        hit(ray,"HDMI_visible_half_embedded_contact_"+str(j).zfill(2),(x,57.29,z),back,5.21,1,54.87,.02,"visible signal contact")
    hit(ray,"USB_smoked_olive_tongue_leaves_room_underneath",(USB+.28,60.96,PZ+.72),back,7.43,1,55.34,.02,"actual USB tongue behind bezel")
    hit(ray,"DC_independent_low_voltage_center_pin",(DC+.12,60.26,PZ+.08),back,7.16,1,55.06,.023,"center terminal surrounded by annular space")
    for X,Z in ((IRX,16.72),(CHX,CHZ))+tuple((x,16.62) for x,n in BUTTONS):
        if ray(FRONT,(X+.14,-64.2,Z+.19),out,12.59) is not None:raise ValueError("one false front aperture")
    hit(ray,WINDOW,(CHX+.18,-61.9,CHZ+.3),out,9.2,1,-55.49,.019,"independent channel filter slightly recessed")
    hit(ray,IR,(IRX+.18,-61.9,16.72+.3),out,9.2,1,-55.73,.019,"independent red/black window")
    for a in (-26.,0.,26.):
        d=math.tan(math.radians(a));l=math.sqrt(d*d+1.+.081*.081)
        p=(IRX-d*9.65,-63.,16.72-.081*9.65)
        dr=(d/l,1./l,.081/l)
        if ray(FRONT,p,dr,13.13) is not None:raise ValueError("facia masks one IR sightline")
        hit(ray,"Actual_smoked_IR_receiver_eye_in_recess",p,dr,13.12,1,-53.35,.023,"unblocked line of sight to physical sensor eye")
    for x,z,on in display_shape(CHAN)[2]:
        r=ray(DIGITS,(x,-56.26,z),out,5.) is not None
        if on!=r:raise ValueError("original seven segment channel not right-reading")
    for x,n in BUTTONS:
        hit(ray,n+"_Independent_tactile_face_button",(x+.14,-64.111,16.7),out,10.,1,-57.8,.02,"separate physical control")
    for items,n,sgn in ((FS,INK_F,-1.),(RS,INK_R,1.)):
        for word,x,z,k in items:
            for a,b,on in glyph(word,x,z,k):
                val=ray(n,(-sgn*a,sgn*61.8,b),(0.,-sgn,0.),9.95) is not None
                if val!=on:raise ValueError(word+" reversed front/rear label")
    return {"real_recessed_rear_ports":5,"integral_unique_coax_thread_turns":12,
            "connection_visible_thread_pitch_mm":.79375,"real_HDMI_contacts":19,"clear_bottom_vents":7,
            "right_reading_idle_channel":CHAN,"IR_clear_yaw_degrees":[-26,0,26],"decoding_appearance_asset_only":True}

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={FRONT:-8,REAR:-8,BASE:-12,"HDMI_keyed_true_blank_side_around_connector_tongue":0,
         "USB_open_metal_socket_surround":0,"DC_empty_annular_gold_wall_in_socket":0}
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
    return {"format":label,"passed":True,"parts":rows,"actual_interface_geometry":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("actual distinct parts and UV export")
        x=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q["materials"]]
        if sum(v>.8 for v in x)!=2:raise ValueError("both different physical front filters required")
        d["exported_independent_optical_filters"]=2
    print("H068 QA "+json.dumps(d),flush=True)


def hexagon(x,z,r):
    q=circle(x,z,r,6);v=[]
    for a,b in zip(q,q[1:]+q[:1]):
        for j in range(10):
            f=j/10;v.append(tuple((1.-f)*i+f*k for i,k in zip(a,b)))
    return v

def connected(c):
    cable=mat("Photo only graphite braided HDMI insulation",.73,(.066,.05,.047),.03)[0]
    aerial=mat("Photo only dark oxblood aerial cable",.674,(.159,.069,.056),.05)[0]
    metal=mat("Photo only aerial test connector nickel",.37,(.46,.426,.354),.74)[0]
    pin=mat("Photo only inner coax pin",.332,(.742,.517,.25),.81)[0]
    x=RF[0][0];z=PZ
    hollow(c,"Photo only real hollow hex aerial screw nut",hexagon(x,z,6.34),circle(x,z,5.07,60),57.67,65.12,metal)
    disc(c,"Photo only central antenna male envelope with .10mm nominal radial clearance",x,z,58.48,70.5,.47,0.,pin)
    disc(c,"Photo only independently closed coax plug dielectric and strain relief",x,z,65.12,77.15,4.83,0.,aerial)
    wire=[(x,74.0,z),(x-.23,88.22,z-.7),(x-2.24,103.48,z-3.45),
          (x-6.34,120.0,z-7.35),(x-13.99,140.48,4.71),(x-26.44,155.3,2.13),
          (x-51.08,169.38,2.09),(x-78.96,187.6,2.09),(x-116.1,216.,2.09)]
    pipe(c,"Photo only connected aerial cable bows down to bench",wire,1.83,aerial,True,(0.,0.,1.))
    hdmi_sleeve(c,"Photo only fitted keyed HDMI male shell and clearance for the real tongue",51.82,65.22,.823,.933,metal)
    rr(c,"Photo only HDMI overmold and flexible strain boot",HDMI,PZ,8.49,4.66,1.93,57.00,74.38,cable,xz)
    wire=[(HDMI,71.48,z),(HDMI+.18,86.38,z-.39),(HDMI+1.59,101.85,z-2.37),
          (HDMI+5.03,120.5,z-6.71),(HDMI+11.23,141.48,4.25),(HDMI+23.17,160.04,2.16),
          (HDMI+40.14,178.61,2.10),(HDMI+64.91,197.13,2.1),(HDMI+102.8,226.,2.1)]
    pipe(c,"Photo only HDMI output cable leading to display off camera",wire,1.92,cable,True,(0.,0.,1.))

def alter(sc,c,a):
    if a.view=="connected":connected(c)
    if a.view=="channel":
        m1=sc.objects[DIGITS].data.materials[0]
        d="Dark_unselected_channel_display_segment_body";m0=sc.objects[d].data.materials[0]
        for n in (d,DIGITS):bpy.data.objects.remove(sc.objects[n],do_unlink=True)
        channel(c,"12.1",m1,m0);bpy.context.view_layer.update()
        for x,z,on in display_shape("12.1")[2]:
            r=cast(sc.objects[DIGITS],(x,-56.26,z),(0.,1.,0.),5.) is not None
            if on!=r:raise ValueError("photo-only alternate channel is not 12.1")
    if a.view=="ir":
        o=sc.objects[IR];o.matrix_world=Matrix.Translation(Vector((-.002,-.007,.012)))@o.matrix_world
    if a.view=="underbody":
        meshes=[o for o in sc.objects if o.type=="MESH"]
        r=Matrix.Rotation(math.pi,4,"X")
        z=min((r@o.matrix_world@v.co).z for o in meshes for v in o.data.vertices)
        r=Matrix.Translation(Vector((0.,0.,.0001-z)))@r
        for o in meshes:o.matrix_world=r@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    c=collection("Photo only • quiet analog-terrestrial listening bench",sc.collection);alter(sc,c,a)
    table=mat("Photo only slate warm-taupe shelf, distinct from warm cap",.782,(.124,.147,.151))[0]
    coat_rect(c,"Photo only extra-wide grey blue oak shelf for directional shadow",-544.,544.,-478.,438.,-25.,-.16,table,r=11.,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.85 if a.view in ("hero","underbody","ir") else .69))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.18
    sc.world=bpy.data.worlds.new("Photo only • muted alabaster wall bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.518,.532,.492,1.)
    bg.inputs["Strength"].default_value=.29
    s=-1. if a.view in ("rear","connected") else 1.
    for label,p,w,ws,hs,col,look in (
        ("Sloped warm window from camera left",(-.155,-s*.257,.235),11.9,.152,.114,(1.,.856,.737),(0.,-.01,.017)),
        ("Raking contrast wash for rear threads and brushed trim",(.174,-s*.11,.112),6.7,.056,.096,(.809,.908,1.),(.021,s*.035,.016)),
        ("Soft thin rear edge",(-.078,s*.128,.156),6.7,.082,.137,(1.,.887,.757),(.0,s*.019,.024)),
        ("Quiet top neutral fill",(.05,-s*.129,.248),4.6,.174,.151,(.928,.946,1.),(0.,-s*.019,.021))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((.163,-.265,.148),(0.,-.004,.017),.251),
           "front":((.021,-.264,.05),(0.,-.049,.017),.196),
           "channel":((-.009,-.202,.055),(-.009,-.057,.018),.094),
           "rear":((-.086,.274,.096),(0.,.051,.015),.227),
           "connected":((-.094,.273,.153),(-.025,.064,.015),.236),
           "underbody":((.086,-.162,.22),(0.,0.,.026),.215),
           "ir":((-.085,-.144,.073),(-.056,-.055,.020),.076)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
