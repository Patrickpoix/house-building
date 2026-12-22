"""H069 • Meadow Circuit, original living-room cartridge gaming console.
Functional precedents only (not a replica): Nintendo's inserted game cards and
TV HDMI mode; Sony's console cooling clearances and peripheral USB interfaces.
https://www.nintendo.com/us/gaming-systems/switch/tech-specs/
https://en-americas-support.nintendo.com/app/answers/detail/a_id/22403/p/988
https://www.playstation.com/en-us/support/hardware/ps5/
Inert product visualization with a real keyed cartridge well and hinged lid,
vented stacked radial grille and separate internal nine-blade cooling fan.
No proprietary media, instructions, circuitry, firmware or operating claims.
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
from h038_loam_room_thermostat import skin

ID="H069"
REFS=("https://www.nintendo.com/us/gaming-systems/switch/tech-specs/",
      "https://en-americas-support.nintendo.com/app/answers/detail/a_id/22403/p/988",
      "https://www.playstation.com/en-us/support/hardware/ps5/")
FANX=-57.7;FANY=8.6
TOP="Top_shell_with_fan_well_and_real_cartridge_aperture"
GRILLE="Continuous_two_ring_radial_grille_with_24_open_slots"
OUTER_FRAME="Closed_round_removable_fan_mount_ring"
FRONT="Real_perforated_console_fascia"
REAR="Rear_panel_four_jack_holes_and_five_true_intakes"
WELL="Internal_upper_game_card_guiding_throat"
LX=56.7;LY=-27.9;AXIS=-19.75;ZAX=70.68
LID="Independent_pivoting_matte_cartridge_lid"
LIP="Movable_lid_edge_warm_finger_recess"
HINGE="Independent_axle_inside_console_game_card_hinge"
CARDW=32.2;CARDD=4.85
USB_A=64.5;USB_C=82.23;PAIR=102.5;PWR=-106.15
PZ=35.78;HDMI=-16.3;NET=19.3;RA=-55.25;DC=-83.05
INT=(53.8,69.9,86.0,102.1,118.2)
EXPECTED=147
INK_F="Normal_reading_meadow_circuit_front_mark_and_port_labels"
INK_R="Normal_reading_console_video_power_and_USB_back_labels"
INK_T="Normal_reading_top_game_card_identity"
FONT={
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
FS=(("MEADOW CIRCUIT",-88.5,43.49,.96),("PLAY SYSTEM",-88.3,33.25,.61),
    ("USB",65.39,25.36,.60),("PAIR",96.67,25.32,.548))
RS=(("VIDEO",5.1,49.45,.647),("LAN",-27.37,49.03,.638),("USB",49.64,49.58,.602),
    ("DC",79.63,49.19,.617),("AIR IN",-117.24,48.17,.61))
TS=(("GAME CARD",34.,-42.79,.66),)
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","front","rear","card","air","service","door"),default="hero")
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



def grate(c,m):
    r=(7.8,15.8,31.7,34.2,50.5,53.65);N=96
    def present(j,k):
        if not 0<=j<len(r)-1:return False
        return not (j in (1,3) and 1<=((k-(4 if j==3 else 0))%8)<=5)
    v=[];f=[];u=[];mp={}
    def vertex(j,k,s):
        k%=N;b=j,k,s
        if b not in mp:
            a=math.tau*k/N;mp[b]=len(v);v.append((FANX+r[j]*math.cos(a),FANY+r[j]*math.sin(a),67.8+s*3.2))
        return mp[b]
    def face(q):
        ids=tuple(vertex(*p) for p in q);f.append(ids)
        if len({v[i][2] for i in ids})==1:
            u.append(tuple(((v[i][0]-FANX)/109.+.5,(v[i][1]-FANY)/109.+.5) for i in ids))
        else:
            l=math.dist(v[ids[0]][:2],v[ids[1]][:2])/109.
            u.append(((0.,.0),(l,.0),(l,3.2/109.),(0.,3.2/109.)))
    for j in range(len(r)-1):
        for k in range(N):
            if not present(j,k):continue
            p=[(j,k),(j+1,k),(j+1,k+1),(j,k+1)]
            face([(a,b,1) for a,b in p]);face([(a,b,0) for a,b in reversed(p)])
            neighbors=((j,k-1),(j+1,k),(j,k+1),(j-1,k))
            for i,q in enumerate(neighbors):
                if present(*q):continue
                a,b=p[i];d,e=p[(i+1)%4]
                face(((a,b,0),(d,e,0),(d,e,1),(a,b,1)))
    return geom(c,GRILLE,v,f,u,m)

def deck(c,m):
    clay,green,copper,base,cream,light,dark,darkgreen,tin,leaf,teal,gold,rubber=m
    loft(c,"Warm_thumbnail_rounded_base_bevel",((125.35,85.8,13.8,6.55),(130.15,90.6,15.72,8.45),
         (132.1,91.71,16.85,10.64),(132.33,91.98,17.11,12.6)),green)
    loft(c,"Dark_sealed_underside_support_rail",((127.87,87.41,14.03,5.41),(128.9,88.6,14.67,6.6)),dark)
    rr(c,"Independent_matte_lower_internal_frame",0.,.06,126.,87.26,11.88,12.51,14.73,base)
    for s,n in ((1,"R"),(-1,"L")):
        rr(c,n+"_Deep_stone_independent_side_shell",.03,40.34,91.93,27.53,12.16,127.2,132.52,clay,
           lambda y,z,x:(s*x,y,z))
        rr(c,n+"_Fine_recessed_rust_rim_inset",.03,59.46,83.48,.85,.57,132.34,132.72,copper,
           lambda y,z,x:(s*x,y,z))
    for i,(x,y) in enumerate(((-102,-68.),(102.,-68.),(-102.,67.),(102.,67.))):
        disc(c,"Independent_upper_hardware_rubber_foot_"+str(i),x,y,.0,6.1,10.53,0.,rubber,fn=None)
        disc(c,"Warm_aluminum_foot_insert_ring_"+str(i),x,y,4.93,6.38,11.6,7.1,copper,fn=None)
    geom(c,TOP,*skin((-132.5,0.,132.5),[(FANX,FANY,55.65,55.65,55.59),
         (LX,LY,19.33,9.85,2.43)],66.92,71.33,(-91.93,91.93),32),clay)
    disc(c,OUTER_FRAME,FANX,FANY,65.58,71.07,55.53,53.61,copper,fn=None)
    grate(c,green)
    disc(c,"Separate_satin_grille_center_medallion",FANX,FANY,67.15,71.25,7.82,0.,copper,fn=None)
    disc(c,"Medallion_own_black_annular_detail",FANX,FANY,71.19,71.46,3.67,2.93,dark,fn=None)
    front=[(PWR,PZ,6.85,6.81,4.67),(USB_A,PZ,7.62,3.87,1.83),(USB_C,PZ,5.5,2.87,2.39),
           (PAIR,PZ,3.55,3.52,2.23)]
    geom(c,FRONT,*skin((-131.31,-7.65,73.83,91.32,131.31),front,-92.41,-88.31,(12.03,66.94),24),green,xz)
    rear=[(DC,PZ,5.67,5.67,5.59),(RA,PZ,7.71,3.72,1.76),(HDMI,PZ,8.53,3.52,1.78),
          (NET,PZ,8.39,6.55,1.58)]
    rear.extend((x,34.62,2.32,10.54,1.98) for x in INT)
    b= [-131.31]+[(p[0]+q[0])*.5 for p,q in zip(rear,rear[1:])]+[131.31]
    geom(c,REAR,*skin(b,rear,88.22,92.24,(12.05,66.93),24),green,xz)
    for x in INT:
        rr(c,"Air_intake_recessed_dark_baffle_brace_"+str(x),x,34.65,3.68,12.14,1.64,76.21,79.07,dark,xz)
    for s,n in ((1,"R"),(-1,"L")):
        rr(c,n+"_Chassis_rear_finger_relief_lower",s*109.2,20.21,13.61,3.54,1.73,92.14,92.69,base,xz)

def blade(c,n,t,m):
    # Nine solid swept vanes, pitching from root to tip, not a textured disc.
    geomset=((15.85,-10.),(22.,-10.1),(31.9,-12.9),(42.7,-23.0),(45.35,-21.1),
             (46.2,-14.4),(43.7,-6.8),(36.4,-4.0),(24.8,2.45),(15.4,9.92))
    pts=[(FANX+r*math.cos(math.radians(a)+t),FANY+r*math.sin(math.radians(a)+t)) for r,a in geomset]
    def zh(x,y):
        u=x-FANX;v=y-FANY;r=math.hypot(u,v);k=math.atan2(v*math.cos(t)-u*math.sin(t),u*math.cos(t)+v*math.sin(t))
        return 51.72+.162*(r-15.)+1.2*math.sin(k*3.28)
    return geom(c,n,*blank(pts,zh,lambda x,y:zh(x,y)+1.86),m)

def thermal(c,m):
    clay,green,copper,base,cream,light,dark,darkgreen,tin,leaf,teal,gold,rubber=m
    disc(c,"Independent_fan_shroud_with_actual_radius_47_28",FANX,FANY,46.80,64.85,51.34,47.28,base,fn=None)
    disc(c,"Thin_damping_foam_ring_sits_above_fan",FANX,FANY,64.83,66.84,52.57,47.8,rubber,fn=None)
    disc(c,"Solid_axial_fan_Hub",FANX,FANY,48.72,57.61,17.25,0.,base,fn=None)
    disc(c,"Centered_round_fan_bearing_keeper",FANX,FANY,57.56,59.71,5.43,0.,copper,fn=None)
    disc(c,"Copper_center_circlip_in_a_dark_hub",FANX,FANY,59.64,60.05,3.62,2.25,tin,fn=None)
    for i in range(9):blade(c,"Thermal_fan_solid_swept_vane_"+str(i+1).zfill(2),math.tau*i/9,leaf)
    for i in range(4):
        t=math.radians(45.+90.*i)
        x=FANX+49.7*math.cos(t);y=FANY+49.7*math.sin(t)
        disc(c,"Individual_fan_suspension_fastener_"+str(i),x,y,65.7,67.16,1.65,0.,tin,fn=None)
    rr(c,"Non_schematic_visible_internal_mainboard",22.5,-15.28,101.4,66.1,9.2,28.9,31.65,darkgreen)
    for y in (-25.,29.7):
        rr(c,"Visible_cooling_tunnel_molded_support_"+str(y),FANX,y,49.6,8.15,3.09,32.4,35.4,base)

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

def hinge(c,n,a,b,ro,ri,m):
    return disc(c,n,AXIS,ZAX,a,b,ro,ri,m,lambda y,z,x:(x,y,z))
def game(c,m):
    clay,green,copper,base,cream,light,dark,darkgreen,tin,leaf,teal,gold,rubber=m
    rr(c,LID,LX,LY-.84,18.9,8.82,1.89,69.64,71.21,green)
    rr(c,LIP,LX,LY-8.9,7.41,.665,.49,70.49,71.44,copper)
    geom(c,WELL,*skin((LX-18.92,LX+18.92),[(LX,LY,16.58,2.736,.73)],
         63.44,65.74,(LY-5.47,LY+5.47),24),base)
    for s,n in ((-1,"L"),(1,"R")):
        rr(c,n+"_Full_vertical_game_card_channel_guide",LX+s*17.22,LY,.655,2.73,.51,50.04,63.52,green)
    rr(c,"Rear_friction_card_guide_leave_real_vertical_gap",LX,LY+3.01,16.57,.275,.195,50.05,63.52,darkgreen)
    rr(c,"Front_friction_card_guide_leave_real_vertical_gap",LX,LY-3.01,16.57,.275,.195,50.05,63.52,darkgreen)
    rr(c,"Exact_blind_game_card_mechanical_seating_stop",LX,LY,16.55,2.71,.714,47.27,50.2,base)
    for i in range(11):
        x=LX+(i-5)*2.51
        rr(c,"Separate_inert_gold_card_contact_"+str(i+1).zfill(2),x,LY+2.687,.43,.181,.121,50.24,55.87,gold)
    hinge(c,HINGE,LX-18.42,LX+18.42,.69,0.,tin)
    for k,(x,a,b) in enumerate(((LX-15.3,-1.67,1.67),(LX+15.3,-1.67,1.67))):
        hinge(c,"Fixed_console_barrel_over_real_hinge_pin_"+str(k),x+a,x+b,1.63,.72,base)
    for k,x in enumerate((LX-9.88,LX+9.88)):
        hinge(c,"Moving_card_lid_barrel_"+str(k),x-2.31,x+2.31,1.57,.71,green)
        rr(c,"Hinge_leaf_joined_to_moving_lid_"+str(k),x,AXIS-1.61,2.01,1.45,.58,69.69,71.14,green)
    # Print on the surrounding top surface, normal orientation from the seated user.
    write(c,INK_T,TS,71.26,71.49,cream,fn=None)

def socket_a(c,n,x,m,front=False):
    clay,green,copper,base,cream,light,dark,darkgreen,tin,leaf,teal,gold,rubber=m
    s=-1. if front else 1.
    fn=lambda a,b,d:(a,s*d,b);a=87.95;b=92.58
    geom(c,n+"_real_USB_A_surround",*skin((x-7.75,x+7.75),[(x,PZ,6.21,2.35,.446)],a,b,
          (PZ-3.57,PZ+3.57),24),tin,fn)
    rr(c,n+"_dark_USB_A_depth_stop",x,PZ,6.17,2.30,.378,85.21,85.89,base,fn)
    rr(c,n+"_recessed_USB_A_teal_tongue",x,PZ+.77,5.71,.548,.371,85.87,91.30,teal,fn)
    for i in range(4):
        rr(c,n+"_three_D_USB_A_contact_"+str(i),x+(i-1.5)*2.39,PZ+.196,.431,.073,.061,87.26,90.87,gold,fn)

def interface(c,m):
    clay,green,copper,base,cream,light,dark,darkgreen,tin,leaf,teal,gold,rubber=m
    socket_a(c,"Front",USB_A,m,True);socket_a(c,"Rear",RA,m)
    geom(c,"Independent_USB_C_rounded_body_true_oval_recess",*skin((USB_C-5.67,USB_C+5.67),
          [(USB_C,PZ,4.22,1.84,1.57)],-92.59,-87.36,(PZ-2.95,PZ+2.95),24),tin,xz)
    rr(c,"USB_C_centered_genuine_internal_tongue",USB_C,PZ-.06,3.25,.454,.33,-91.16,-87.02,teal,xz)
    rr(c,"USB_C_deep_socket_stop",USB_C,PZ,4.18,1.79,1.48,-87.36,-86.26,base,xz)
    for i in range(9):
        rr(c,"USB_C_one_visible_independent_pad_"+str(i),USB_C+(i-4)*.685,PZ+.405,.173,.062,.042,
           -90.47,-88.28,gold,xz)
    for x,r,n in ((PWR,6.72,"pwr"),(PAIR,3.45,"pair")):
        disc(c,n+"_independent_recessed_button_bezel",x,PZ,-92.82,-88.05,r,r-.89,copper)
        disc(c,n+"_tactile_axial_button",x,PZ,-93.82 if n=="pwr" else -93.17,-87.79,r-.935,0.,base)
    disc(c,"Steady_warm_dual_light_guide_status",PWR,PZ,-94.022,-93.76,1.2,0.,light)
    rr(c,"Satin_warm_front_horizontal_status_light_pipe",-37.8,20.98,20.6,.76,.59,-92.75,-92.36,light,xz)
    hollow(c,"Keyed_rear_HDMI_video_out_surround",keyed(HDMI,PZ,1.122),keyed(HDMI,PZ,1.0),87.69,92.71,tin)
    rr(c,"Independent_HDMI_recessed_center_tongue",HDMI,PZ+.24,5.25,.574,.234,86.35,91.37,base,xz)
    rr(c,"Rear_HDMI_inert_depth_stop",HDMI,PZ,7.66,2.7,.9,85.98,86.45,base,xz)
    for i in range(19):
        x=HDMI+((i-4.5) if i<10 else (i-14.0))*.987;z=PZ+(.826 if i<10 else -.347)
        rr(c,"Separate_console_HDMI_finger_"+str(i+1).zfill(2),x,z,.215,.071,.052,88.01,91.06,gold,xz)
    # Rear network socket includes the latch floor profile, not an ink decal.
    def eth(w):
        q=((-6.75,4.7),(6.75,4.7),(6.75,-3.55),(3.56,-3.55),(3.56,-5.05),
           (-3.56,-5.05),(-3.56,-3.55),(-6.75,-3.55))
        return [(NET+a*w,PZ+b*w) for a,b in q]
    hollow(c,"Actually_recessed_LAN_jack_with_keyed_latch",eth(1.19),eth(1.),85.81,92.58,tin)
    rr(c,"LAN_dark_deep_latch_base",NET,PZ,7.93,5.96,.95,84.86,85.86,base,xz)
    for i in range(8):
        x=NET+(i-3.5)*1.01
        rr(c,"Visible_LAN_upper_independent_contact_"+str(i+1),x,PZ+4.322,.214,.366,.178,86.03,89.65,gold,xz)
    disc(c,"DC_bored_console_inlet_housing",DC,PZ,85.95,93.18,5.42,2.93,dark)
    disc(c,"DC_real_brass_annulus_recess_in_console",DC,PZ,87.48,92.86,2.94,2.59,copper)
    disc(c,"DC_independent_deep_center_pin_in_console",DC,PZ,86.15,91.26,.771,0.,tin)
    disc(c,"DC_blind_bottom_termination",DC,PZ,85.66,86.65,2.944,0.,base)
    write(c,INK_F,FS,-92.63,-92.39,cream)
    write(c,INK_R,RS,92.21,92.45,cream,rev)


def materials():
    clay=mat("H069 warm pearled cinnamon sand rounded hull",.484,(.396,.261,.164),.24)[0]
    green=mat("H069 ground olive front frame and dark radial grille",.436,(.113,.169,.121),.47)[0]
    copper=mat("H069 softly brushed aged copper accent",.393,(.486,.276,.127),.70)[0]
    base=mat("H069 coal-green polymer internal",.608,(.051,.074,.051),.12)[0]
    cream=mat("H069 pale warm gray applied legends",.573,(.776,.672,.482),.15)[0]
    light,b=mat("H069 gentle amber activity light guide",.284,(.876,.37,.07))
    b.inputs["Emission Color"].default_value=(1.,.393,.085,1.);b.inputs["Emission Strength"].default_value=.64
    dark=mat("H069 satin black carbon",.529,(.039,.038,.031),.16)[0]
    darkgreen=mat("H069 muted oxidized sage chassis slabs",.496,(.176,.233,.165),.27)[0]
    tin=mat("H069 toasted neutral polished nickel",.331,(.502,.455,.37),.78)[0]
    leaf=mat("H069 fan vanes, toasted sienna within charcoal shroud",.46,(.404,.189,.087),.51)[0]
    teal=mat("H069 dark petrol independent peripheral contact tongues",.418,(.055,.191,.167),.11)[0]
    gold=mat("H069 light bronze plated signal contacts",.309,(.695,.499,.232),.86)[0]
    rubber=mat("H069 soft charcoal underside elastomer",.721,(.044,.049,.04),.02)[0]
    return clay,green,copper,base,cream,light,dark,darkgreen,tin,leaf,teal,gold,rubber

def product(c,m):
    deck(collection("01 • Tapered two tone case with open cooling and port apertures",c),m)
    thermal(collection("02 • Editable nine-vane real axial fan and suspension",c),m)
    game(collection("03 • Real keyed game card well, axle and lid",c),m)
    interface(collection("04 • Six interfaces with separate contact guides",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H069 Meadow Circuit • original home cartridge game console",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original game console appearance. An inert geometric cartridge and cooling mechanism model only. No software, electronics, signal, airflow rate or performance."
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



def polar(x,y,r,a):
    b=math.radians(a);return x+r*math.cos(b),y+r*math.sin(b)

def inspect_geometry(ray):
    down=(0.,0.,-1.);back=(0.,-1.,0.);forward=(0.,1.,0.)
    for i in range(12):
        for r,sa,block in ((24.22,12.,False),(24.22,1.81,True),(42.85,27.11,False),(42.85,17.21,True)):
            x,y=polar(FANX,FANY,r,i*30.+sa)
            g=ray(GRILLE,(x,y,78.13),down,16.02)
            if (g is not None)!=block:raise ValueError("real open vs closed radial heat path")
            if ray(TOP,(x,y,81.6),down,19.0) is not None:raise ValueError("mask below actual grille")
    hit(ray,"Independent_fan_shroud_with_actual_radius_47_28",(FANX+49.0,FANY+.42,76.),down,21.,2,64.85,.022,
        "physical fan ring bounds the blades")
    for i in range(9):
        n="Thermal_fan_solid_swept_vane_"+str(i+1).zfill(2)
        x,y=polar(FANX,FANY,32.23,i*40.-8.05)
        k=ray(n,(x,y,65.59),down,22.9)
        if k is None or not 53.5<k[2]<59.2:raise ValueError(n+" separate curved physical impeller blade is missing")
    for rr in (.2,15.99,-15.99):
        X=LX+rr;Y=LY+.12
        if ray(TOP,(X,Y,80.0),down,18.) is not None:
            raise ValueError("game cassette can't enter the actual top aperture")
        if ray(WELL,(X,Y,69.),down,8.1) is not None:
            raise ValueError("separate game-card throat masked")
        hit(ray,"Exact_blind_game_card_mechanical_seating_stop",(X,Y,65.),down,20.,2,50.20,.024,
            "actual geometric seating stop for card")
    for x in (LX-17.31,LX+17.31):
        hit(ray,WELL,(x,LY+.18,69.0),down,9.1,2,65.74,.022,"solid lip outside card width")
    for y in (LY+3.34,LY-3.34):
        hit(ray,WELL,(LX+.47,y,69.0),down,9.1,2,65.74,.022,"solid edge outside card thickness")
    hit(ray,HINGE,(LX+.155,AXIS+.12,75.9),down,8.4,2,ZAX+.6795,.021,"physical hinge shaft rather than painted split")
    hit(ray,LID,(LX+.66,LY+.37,78.6),down,11.1,2,71.21,.022,"closed independent game card lid")
    for X,z in ((PWR,PZ+.12),(PAIR,PZ-.11),(USB_C,PZ-.8),(USB_A,PZ-.62)):
        if ray(FRONT,(X+.08,-100.16,z),forward,17.31) is not None:raise ValueError("real front cutout masked")
    for X,z in ((DC,PZ+.22),(RA,PZ-.57),(HDMI,PZ-.89),(NET,PZ+.18))+tuple((x,34.73) for x in INT):
        if ray(REAR,(X+.12,99.1,z),back,14.0) is not None:raise ValueError("actual rear cutout masked")
    for X,name in ((USB_A,"Front"),(RA,"Rear")):
        d=-1. if name=="Front" else 1.
        if ray(name+"_real_USB_A_surround",(X+.18,d*99.88,PZ-1.22),(0.,-d,0.),17.) is not None:
            raise ValueError("real USB-A connector mouth")
        hit(ray,name+"_recessed_USB_A_teal_tongue",(X+.27,d*100.1,PZ+.79),(0.,-d,0.),13.,1,d*91.30,.022,
            "independent USB peripheral data tongue")
    if ray("Independent_USB_C_rounded_body_true_oval_recess",(USB_C+.19,-99.82,PZ-.92),forward,14.0) is not None:
        raise ValueError("real front USB C recess")
    hit(ray,"USB_C_centered_genuine_internal_tongue",(USB_C+.13,-99.45,PZ+.02),forward,11.2,1,-91.16,.023,"separate USB-C tongue")
    if ray("Keyed_rear_HDMI_video_out_surround",(HDMI+.18,99.6,PZ-1.07),back,15.) is not None:
        raise ValueError("blocked HDMI output mouth")
    hit(ray,"Keyed_rear_HDMI_video_out_surround",(HDMI+6.25,99.6,PZ-2.05),back,12.,1,92.71,.024,"keyed edge")
    if ray("Actually_recessed_LAN_jack_with_keyed_latch",(NET+.16,100.62,PZ-4.28),back,16.5) is not None:
        raise ValueError("LAN latch space is not open")
    hit(ray,"Actually_recessed_LAN_jack_with_keyed_latch",(NET+4.06,99.62,PZ-4.03),back,13.9,1,92.58,.024,
        "blocked polarizing region beside LAN latch")
    hit(ray,"DC_independent_deep_center_pin_in_console",(DC+.17,99.56,PZ+.12),back,12.1,1,91.26,.022,"true separate DC center pin")
    for items,n,sgn in ((FS,INK_F,-1.),(RS,INK_R,1.),(TS,INK_T,0.)):
        for word,x,z,k in items:
            for a,b,on in glyph(word,x,z,k):
                if sgn:
                    p=(-sgn*a,sgn*98.31,b);d=(0.,-sgn,0.)
                else:p=(a,b,78.91);d=down
                if (ray(n,p,d,12.72) is not None)!=on:raise ValueError("physically reversed marking: "+word)
    return {"closed_grille_parts":1,"real_radial_grille_openings":24,"separate_closed_fan_vanes":9,
            "actual_receiver_card_bay_depth_under_panel_mm":21.13,
            "card_side_clearance_mm":.48,"card_depth_side_clearance_mm":.311,
            "physical_independent_hinge_axis":True,"real_rear_intakes":5,
            "real_peripheral_interfaces":6,"right_reading_case_markings":True}

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={FRONT:-6,REAR:-16,TOP:-2,WELL:0,GRILLE:-48,OUTER_FRAME:0}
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
    ft=inspect_geometry(lambda n,p,d,L:cast(obs[n],p,d,L))
    rr=[]
    for i in range(9):
        o=obs["Thermal_fan_solid_swept_vane_"+str(i+1).zfill(2)]
        p=[o.matrix_world@v.co for v in o.data.vertices]
        rr.append(max(math.hypot(1000.*v.x-FANX,1000.*v.y-FANY) for v in p))
    close(max(rr),46.2,.015,"visible actual fan tips inner clearance")
    ft["nominal_radial_fan_clearance_mm"]=round(47.28-max(rr),3)
    return {"format":label,"passed":True,"parts":rows,"actual_console_geometry":ft}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB separately editable parts / UVs failed")
        d["export_keeps_every_separate_uv_mesh"]=True
    print("H069 QA "+json.dumps(d),flush=True)


def card_xy():
    a,b=CARDW*.5,CARDD*.5;r=.35
    return [(LX+x,LY+y) for x,y in ((-a+r,-b),(-a,-b+r),(-a,b-r),(-a+r,b),(a-r,b),(a,b-r),(a,-b+.79),(a-.81,-b))]

def pose(sc,c,view):
    if view in ("card","door"):
        q=Matrix.Translation(Vector((0.,AXIS/1000.,ZAX/1000.)))
        r=q@Matrix.Rotation(math.radians(-102.),4,"X")@q.inverted()
        for o in sc.objects:
            if o.name in (LID,LIP) or o.name.startswith(("Moving_card_lid_barrel_","Hinge_leaf_joined_to_moving_lid_")):
                o.matrix_world=r@o.matrix_world
    if view=="card":
        body=mat("Photo only warm rust inert game card",.53,(.35,.114,.071))[0]
        mark=mat("Photo only original cream game typography",.58,(.82,.68,.433))[0]
        gold=mat("Photo only dull brass gold edge",.331,(.603,.41,.204),.78)[0]
        # The synthetic witness rests on the modeled blind stop. Fictional art only.
        geom(c,"Photo only original blank game card shaped to keyed bay",*blank(card_xy(),flat(50.23),flat(85.08)),body)
        rr(c,"Photo only soft front inset game card printed plate",LX,78.1,14.72,5.93,1.21,LY-CARDD*.5-.18,LY-CARDD*.5+.05,body,xz)
        write(c,"Photo only original MOSS RUN title",(("MOSS RUN",LX-12.55,81.4,.533),),
              LY-CARDD*.5-.27,LY-CARDD*.5-.13,mark)
        for i in range(8):
            rr(c,"Photo only brass card pad "+str(i),LX+(i-3.5)*3.17,54.65,.53,2.17,.37,LY+CARDD*.5-.05,LY+CARDD*.5+.09,gold,xz)
    if view=="service":
        m=Matrix.Translation(Vector((-.016,.019,.028)))
        seen={GRILLE,OUTER_FRAME,"Separate_satin_grille_center_medallion","Medallion_own_black_annular_detail"}
        for o in sc.objects:
            if o.name in seen:o.matrix_world=m@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    c=collection("Photo only • quiet modern living console tabletop",sc.collection);pose(sc,c,a.view)
    table=mat("Photo only matte cool eucalyptus gray shelf",.796,(.129,.151,.143))[0]
    coat_rect(c,"Photo only studio floor catches yoke/case contact",-624.,624.,-526.,545.,-25.,-.18,table,r=14.,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.89 if a.view in ("hero","air","service","door","card") else .68))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.15
    sc.world=bpy.data.worlds.new("Photo only • green-gray natural room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.511,.515,.478,1.)
    bg.inputs["Strength"].default_value=.32
    s=-1. if a.view=="rear" else 1.
    lights=(
        ("Warm medium large key along front",(-.255,-s*.294,.276),25.4,.232,.159,(1.,.844,.710),(0.,-s*.055,.046)),
        ("Cool strips across olive shadow and copper chamfer",(.224,-s*.065,.122),11.5,.082,.152,(.80,.919,1.),(.037,s*.014,.04)),
        ("Warm shoulder gradient falls over top grille",(-.082,s*.173,.282),15.7,.160,.106,(1.,.868,.765),(-.027,s*.041,.061)),
        ("Quiet warm room bounce",(.081,-s*.155,.267),9.03,.203,.205,(.926,.938,.887),(0.,-s*.04,.035)))
    if a.view=="service":
        lights+=(("Photo modeling light inside open fan",(.054,-.018,.267),4.8,.063,.086,(1.,.867,.683),(-.056,.011,.054)),)
    for n,p,w,ws,hs,col,look in lights:
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((.235,-.404,.28),(0.,-.006,.035),.358),
           "front":((.045,-.406,.131),(0.,-.086,.037),.288),
           "rear":((-.161,.414,.159),(0.,.082,.037),.323),
           "card":((.13,-.213,.156),(.053,-.026,.074),.118),
           "door":((.116,-.158,.178),(.055,-.026,.071),.107),
           "air":((-.087,-.061,.322),(-.048,.005,.067),.154),
           "service":((.041,-.137,.269),(-.051,.01,.073),.194)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
