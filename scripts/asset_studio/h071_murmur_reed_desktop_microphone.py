"""H071 • Murmur Reed original side-address USB-style desktop microphone.
Functional references only: compact condenser and adjustable stand by RØDE,
adjustable yoke construction by Shure. Not a replica and no performance claim.
https://rode.com/en-us/products/nt-usb-mini
https://www.shure.com/en-US/docs/guide/MV7
Real curved perforated front shield, separate woven screen, damped independent
capsule, true connections and tilting assembly. No electronics or calibration.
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
from h038_loam_room_thermostat import skin,onhole,clip_corner
ID="H071"
REFS=("https://rode.com/en-us/products/nt-usb-mini","https://www.shure.com/en-US/docs/guide/MV7")
PZ=128.3;CZ=179.99
GRILLE="Mic_Curved_perforated_integral_primary_grille"
CAGE="Mic_True_independent_capsule_mount_suspension_cage"
YOKE="Continuous_copper_yoke_and_true_pivot_mounting"
HOOP="Mic_Curved_independent_removable_grille_frame"
FRONT="Mic_Lower_front_body_with_real_adjustment_and_mute_apertures"
REAR="Mic_Rear_housing_with_actual_monitor_and_USB_apertures"
CAPSULE="Mic_Actual_31point4_diameter_visual_capsule_membrane"
LEG_F="Mic_Correct_reading_front_Murmur_Reed_and_mute_legend"
LEG_R="Mic_Correct_reading_rear_USB_and_MON_legends"
ALT=-28.
NX=14;NY=17
DX=2.947;DZ=2.935;R=.92
W=NX*DX/2.;HZ=NY*DZ/2.
EXPECTED=129
FONT={
"1":"00100/01100/00100/00100/00100/00100/01110","2":"01110/10001/00001/00010/00100/01000/11111",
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
FS=(("MURMUR REED",-17.11,137.1,.537),("MUTE",-15.81,106.01,.401),("LEVEL",3.44,106.01,.409))
RS=(("USB",4.68,105.59,.479),("MON",-14.16,105.59,.486))
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","front","weave","service","tilt","rear","pivot","desk"),default="hero")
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






def stand(c,m):
    grain,umber,copper,screen,mesh,ink,brass,damp,label,amber,olive,steel=m
    def ring(n,seq,M):
        v=[];ff=[];uv=[];N=112
        for x,y,z in seq:
            v.extend((x*math.cos(i*math.tau/N),y*math.sin(i*math.tau/N),z) for i in range(N))
        for j in range(len(seq)-1):
            for i in range(N):
                k=(i+1)%N;a=j*N;b=a+N;ff.append((a+i,a+k,b+k,b+i))
                uv.append(((i/N,j/7),((i+1)/N,j/7),((i+1)/N,(j+1)/7),(i/N,(j+1)/7)))
        for j in (0,len(seq)-1):
            q=list(range(j*N,(j+1)*N));q=q[::-1] if j==0 else q
            ff.append(tuple(q));uv.append(tuple((.5+v[i][0]/118.,.5+v[i][1]/92.) for i in q))
        return geom(c,n,v,ff,uv,M)
    ring("Weighted_cinnamon_desktop_mic_base_with_gentle_bevel",((52.4,38.2,3.15),(55.43,40.12,4.77),
          (57.34,41.62,7.21),(57.32,41.61,10.38),(55.97,40.56,12.68),(53.64,38.91,13.93)),grain)
    ring("Continuous_separated_dark_base_isolation_sole",((50.58,36.56,1.16),(53.03,38.37,2.16),(52.68,38.38,3.89)),damp)
    ring("Base_subtle_copper_lower_joint_bead",((55.74,40.66,5.98),(57.19,41.63,6.25),(57.39,41.66,6.86),(56.71,41.1,7.25)),copper)
    for i,(x,y) in enumerate(((-35.39,-19.12),(35.39,-19.12),(-35.39,19.12),(35.39,19.12))):
        disc(c,"Independent_dense_stand_contact_pad_"+str(i),x,y,.0,2.68,7.53,0.,ink,fn=None)
    disc(c,"Independent_shock_buffer_between_base_and_support",0.,0.,13.28,17.6,16.1,5.51,damp,fn=None)
    disc(c,"Warm_copper_mount_cup_with_real_bore",0.,0.,15.78,22.3,14.4,7.64,copper,fn=None)
    disc(c,"Stepped_mic_riser_shaft_in_stand",0.,0.,17.15,66.93,7.59,0.,umber,fn=None)
    disc(c,"Smoked_light_riser_sleeve_between_metal_ferrules",0.,0.,24.81,61.25,10.14,7.62,grain,fn=None)
    for z in (23.82,60.9):
        disc(c,"Machined_riser_end_cap_gold_groove_"+str(z),0.,0.,z,z+2.46,10.36,7.65,copper,fn=None)
    disc(c,"Isolated_yoke_low_neoprene_mount",0.,0.,63.15,68.49,12.43,6.12,damp,fn=None)
    q=[(-34.6,132.8),(-34.7,100.0),(-31.8,87.63),(-25.8,77.2),(-17.52,69.6),(-8.63,66.48),
       (8.63,66.48),(17.52,69.6),(25.8,77.2),(31.8,87.63),(34.7,100.),(34.6,132.8),
       (33.21,135.73),(30.03,135.73),(28.62,132.91),(28.63,100.96),(25.84,91.71),
       (21.21,82.82),(14.46,76.56),(7.23,73.3),(-7.23,73.3),(-14.46,76.56),(-21.21,82.82),
       (-25.84,91.71),(-28.63,100.96),(-28.62,132.91),(-30.03,135.73),(-33.21,135.73)]
    geom(c,YOKE,*blank(q,flat(-4.33),flat(4.33)),copper,xz)
    for s,n in ((-1,"L"),(1,"R")):
        yz=lambda y,z,x:(s*x,y,z)
        disc(c,n+"_Yoke_independent_neoprene_axis_isolation",0.,PZ,25.32,30.05,6.86,3.25,damp,yz)
        disc(c,n+"_Stepped_real_stand_horizontal_axle",0.,PZ,23.34,36.78,3.14,0.,steel,yz)
        disc(c,n+"_External_copper_thumbnut_and_collar",0.,PZ,34.43,38.36,7.85,3.08,copper,yz)
        disc(c,n+"_Antique_low_profile_thumb_bolt_face",0.,PZ,37.94,39.04,6.67,0.,trimmed(m),yz)
        rr(c,n+"_Real_bolt_driver_slot",0.,PZ,2.74,.381,.33,39.01,39.25,ink,yz)

def trimmed(m):return m[6]

def active(i,j):
    return not ((i in (0,NX-1) and (j in (0,1,NY-2,NY-1))) or
                (i in (1,NX-2) and j in (0,NY-1)))
def frontcurve(x,z,y):
    return x,y+.00522*x*x+.00112*(z-CZ)*(z-CZ),z

def grille(c,m):
    grain,umber,copper,screen,mesh,ink,brass,damp,label,amber,olive,steel=m
    P=16;v=[];f=[];u=[];mp={}
    def vertex(q,y):
        x,z=q;k=round(x,8),round(z,8),y
        if k not in mp:mp[k]=len(v);v.append(frontcurve(x,z,y))
        return mp[k]
    def face(q):
        f.append(tuple(q))
        if len({v[j][1] for j in q})<=1 or max(v[j][1] for j in q)-min(v[j][1] for j in q)>1.48:
            u.append(((0.,0.),(.03,0.),(.03,.028),(0.,.028)))
        else:u.append(tuple((v[j][0]/45.+.5,(v[j][2]-CZ)/53.+.5) for j in q))
    for i in range(NX):
        for j in range(NY):
            cx=-W+DX*(i+.5);cz=CZ-HZ+DZ*(j+.5)
            rim=[];h=[]
            for k in range(4*P):
                a,b=divmod(k,P);t=b/P
                p,q=((2*t-1.,-1.),(1.,2*t-1.),(1.-2*t,1.),(-1.,1.-2*t))[a]
                x=cx+DX*.5*p;z=cz+DZ*.5*q
                x,z=clip_corner(x,z-CZ,W,HZ,4.03);rim.append((x,z+CZ))
                a=math.atan2(q,p);rrr=(R*(.976 if j%2 else 1.0))
                h.append((cx+rrr*math.cos(a),cz+rrr*math.sin(a)))
            a,b=-19.12,-17.78
            if not active(i,j):
                # A triangulated material fan joins the solid non-perforated border.
                L=vertex((cx,cz),a);H=vertex((cx,cz),b)
            for k in range(4*P):
                r=(k+1)%(4*P)
                q,w=rim[k],rim[r]
                A,B,AA,BB=vertex(q,a),vertex(w,a),vertex(q,b),vertex(w,b)
                if active(i,j):
                    p,t=h[k],h[r]
                    C,D,CC,DD=vertex(p,a),vertex(t,a),vertex(p,b),vertex(t,b)
                    face((A,C,D,B));face((AA,BB,DD,CC));face((C,CC,DD,D))
                else:
                    f.extend(((A,L,B),(AA,BB,H)))
                    u.extend(tuple((v[n][0]/45.+.5,(v[n][2]-CZ)/53.+.5) for n in ids) for ids in ((A,L,B),(AA,BB,H)))
                d=k//P
                if (d==0 and j==0) or (d==2 and j==NY-1) or (d==1 and i==NX-1) or (d==3 and i==0):
                    face((A,B,BB,AA))
    geom(c,GRILLE,v,f,u,screen)
    geom(c,HOOP,*skin((-24.15,24.15),[(0.,CZ,W-.15,HZ-.15,4.08)],-19.79,-17.31,(CZ-27.49,CZ+27.49),32),copper,frontcurve)


def woven(c,m):
    wave=.188;pitch=1.471;r=.099
    # Alternating front/back crossover of two truly open rectilinear wire sets.
    for along in (0,1):
        count=33 if along==0 else 27; L=(26 if along==0 else 32);mid=L/2.
        for idx in range(count):
            v=[];f=[];u=[];N=8;nn=L*4+1
            b=pitch*(idx-(count-1)/2.)
            for i in range(nn):
                k=i/4.;a=pitch*(k-mid)
                x,z=(a,b+CZ) if along==0 else (b,a+CZ)
                d=-15.71+(-1. if along else 1.)*wave*math.cos(math.pi*(k+idx))
                for l in range(N):
                    t=math.tau*l/N
                    if along==0:v.append(frontcurve(x,z+r*math.cos(t),d+r*math.sin(t)))
                    else:v.append(frontcurve(x+r*math.cos(t),z,d+r*math.sin(t)))
            for i in range(nn-1):
                a=i*N;b=a+N
                for j in range(N):
                    k=(j+1)%N;f.append((a+j,a+k,b+k,b+j))
                    u.append(((j/N,i/(nn-1)),((j+1)/N,i/(nn-1)),((j+1)/N,(i+1)/(nn-1)),(j/N,(i+1)/(nn-1))))
            for j in (0,nn-1):
                q=tuple(j*N+i for i in (reversed(range(N)) if j==0 else range(N)))
                f.append(q);u.append(tuple((.5+.5*math.cos((i%N)*math.tau/N),.5+.5*math.sin((i%N)*math.tau/N)) for i in q))
            geom(c,"Mic_Woven_true_"+("vertical" if along else "horizontal")+"_strand_"+str(idx).zfill(2),v,f,u,m)

def capsule(c,m):
    grain,umber,copper,screen,mesh,ink,brass,damp,label,amber,olive,steel=m
    disc(c,CAGE,0.,CZ,-9.25,7.16,19.72,17.81,umber)
    disc(c,"Mic_Capsule_true_concentric_outer_crimp",0.,CZ,-9.62,-4.21,16.26,14.62,brass)
    disc(c,CAPSULE,0.,CZ,-8.74,-7.77,15.7,0.,brass)
    disc(c,"Mic_Seated_dark_seal_around_capsule",0.,CZ,-8.52,-5.31,16.44,15.62,damp)
    disc(c,"Mic_Separate_capsule_closed_backplate",0.,CZ,-4.81,.08,16.03,0.,olive)
    disc(c,"Mic_Rear_capsule_tapered_baffle_post",0.,CZ,.04,4.68,6.28,2.8,umber)
    for i in range(4):
        a=math.radians(45.+90.*i);s=math.sin(a);q=math.cos(a)
        pts=((15.97,-.87),(16.35,-1.28),(17.25,-1.06),(18.21,-.91),(18.82,-1.51),
             (19.29,-1.49),(19.66,-.91),(19.66,.91),(19.29,1.49),(18.82,1.51),
             (18.21,.91),(17.25,1.06),(16.35,1.28),(15.97,.87))
        p=[(r*q-t*s,CZ+r*s+t*q) for r,t in pts]
        geom(c,"Mic_Separate_stretch_isolation_rubber_link_"+str(i+1),*blank(p,flat(-7.1),flat(-2.78)),damp,xz)
    rr(c,"Mic_Independent_interior_capsule_cage_lower_internal_foot",0.,CZ-21.62,3.39,4.71,.88,-4.65,4.02,umber,xz)
    woven(c,mesh)
    grille(c,m)

def body(c,m):
    grain,umber,copper,screen,mesh,ink,brass,damp,label,amber,olive,steel=m
    rr(c,"Mic_Upper_seamed_warm_solid_back_motor_cover",0.,175.28,24.32,32.38,9.01,12.48,17.67,grain,xz)
    rr(c,"Mic_Shaped_dark_rear_inner_pickup_chamber",0.,174.98,23.06,31.93,8.64,10.31,12.71,umber,xz)
    for s,n in ((-1,"L"),(1,"R")):
        rr(c,"Mic_"+n+"_Capsule_side_curved_shell_rail",-.16,174.3,14.37,32.56,8.62,20.74,24.62,grain,
           lambda y,z,x:(s*x,y,z))
        rr(c,"Mic_"+n+"_Warm_rear_stone_case_trim",13.78,171.91,.61,29.21,.40,24.45,24.84,copper,
           lambda y,z,x:(s*x,y,z))
        rr(c,"Mic_"+n+"_Lower_preamp_housing_side_rail",-.34,119.24,16.29,26.19,7.43,20.66,24.43,grain,
           lambda y,z,x:(s*x,y,z))
        disc(c,"Mic_"+n+"_Rubber_damped_side_body_bushing",0.,PZ,22.53,25.98,6.08,3.24,damp,
             lambda y,z,x:(s*x,y,z))
    rr(c,"Mic_Satin_rounded_head_top_copper_rim",0.,.39,23.9,17.56,8.57,206.1,209.83,copper)
    rr(c,"Mic_Fine_warm_dark_element_at_crown",0.,.39,23.65,17.3,8.4,209.78,211.7,grain)
    rr(c,"Mic_Soft_rounded_lower_elliptic_sole",0.,.13,24.11,16.25,7.8,93.75,96.85,grain)
    rr(c,"Mic_Thin_separate_matte_copper_head_seam",0.,.01,24.69,16.63,7.54,143.64,145.81,copper)
    rr(c,"Mic_Separate_head_transition_upper_plinth",0.,.12,24.32,15.73,7.82,145.72,150.21,umber)
    geom(c,FRONT,*skin((-24.25,-.23,24.25),[(-9.24,118.19,5.32,5.35,5.23),(8.35,118.19,7.04,7.06,6.9)],
         -18.71,-15.65,(95.44,145.18),24),grain,xz)
    disc(c,"Mic_Separate_recessed_mute_bezel",-9.24,118.19,-19.12,-16.52,5.23,3.51,copper)
    disc(c,"Mic_Matte_amber_mute_switch",-9.24,118.19,-19.52,-16.34,3.44,0.,umber)
    disc(c,"Mic_Dim_amber_status_pin",-9.24,118.19,-19.79,-19.46,.779,0.,amber)
    disc(c,"Mic_Separate_open_gain_knob_collar",8.35,118.19,-20.19,-16.71,7.03,4.53,copper)
    disc(c,"Mic_Visible_gain_knob_axle",8.35,118.19,-22.12,-15.43,4.47,0.,steel)
    disc(c,"Mic_Independent_matte_gain_dial",8.35,118.19,-23.31,-19.9,6.69,0.,umber)
    rr(c,"Mic_Physical_copper_gain_orientation_line",8.35,122.01,.363,1.71,.24,-23.54,-23.29,copper,xz)
    write(c,LEG_F,FS,-18.87,-18.65,label)
    ports=((-10.17,118.75,5.71,3.71,1.74),(10.45,118.75,4.62,4.64,4.58))
    geom(c,REAR,*skin((-24.21,.16,24.21),ports,14.76,17.98,(95.51,145.17),24),grain,xz)
    geom(c,"Mic_Actual_open_USB_C_bezel",*skin((-16.23,-4.13),[(-10.17,118.75,4.28,1.71,1.48)],
         14.86,18.52,(115.23,122.25),24),steel,xz)
    rr(c,"Mic_Separate_usb_tongue_in_a_hollow_socket",-10.17,118.75,3.52,.451,.301,13.88,17.04,olive,xz)
    rr(c,"Mic_Recessed_USB_connector_blind_seat",-10.17,118.75,4.24,1.69,1.47,12.81,13.93,ink,xz)
    disc(c,"Mic_True_round_open_monitor_jack_body",10.45,118.75,13.58,18.42,4.5,1.81,steel)
    disc(c,"Mic_Monitor_jack_recessed_blind_socket_floor",10.45,118.75,12.83,13.69,1.87,0.,umber)
    write(c,LEG_R,RS,17.94,18.19,label,rev)

def materials():
    grain=mat("H071 caramel clay matte coated magnesium exterior",.49,(.36,.211,.13),.28)[0]
    umber=mat("H071 smoky cacao mic body and neutral centers",.454,(.114,.075,.063),.49)[0]
    copper=mat("H071 brushed dusky rose copper rims and yoke",.409,(.446,.205,.119),.72)[0]
    screen=mat("H071 graphite brass perforated windscreen",.461,(.21,.128,.089),.61)[0]
    mesh=mat("H071 fine woven black oxide screen strands",.544,(.067,.056,.051),.42)[0]
    ink=mat("H071 off-black cocoa grip and inner hardware",.641,(.049,.034,.031),.08)[0]
    brass=mat("H071 warm low contrast gold capsule diaphragm",.315,(.643,.449,.193),.77)[0]
    damp=mat("H071 warm mahogany neoprene isolation elements",.683,(.101,.058,.044),.03)[0]
    label=mat("H071 pale biscuit incised label detail",.542,(.798,.671,.45),.06)[0]
    amber,b=mat("H071 quiet warm status bead",.323,(.85,.375,.052))
    b.inputs["Emission Color"].default_value=(1.,.313,.044,1.);b.inputs["Emission Strength"].default_value=.27
    olive=mat("H071 understated chamber olive components",.53,(.108,.149,.091),.15)[0]
    steel=mat("H071 warm grey plated port faces",.365,(.477,.419,.356),.76)[0]
    return grain,umber,copper,screen,mesh,ink,brass,damp,label,amber,olive,steel

def product(c,m):
    stand(collection("01 • Weighted tabletop stand plus copper isolation yoke",c),m)
    body(collection("02 • Hollow capsule housing with true independent controls",c),m)
    capsule(collection("03 • Perforated windscreen, woven wires and floating capsule",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H071 Murmur Reed • original USB-style desktop microphone",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original desktop side address microphone with actual geometry of grille and capsule, without sound or connectivity claims."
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
    out=(0.,1.,0.);back=(0.,-1.,0.)
    exposed=0
    for i in range(NX):
        for j in range(NY):
            x=-W+DX*(i+.5);z=CZ-HZ+DZ*(j+.5)
            v=ray(GRILLE,(x+.11,-29.2,z+.028),out,20.5)
            if (v is None)!=active(i,j):raise ValueError("painted false grille hole or solid outer panel")
            if active(i,j):
                exposed+=1
                if (i+j)%3==0:
                    X=x+1.15;Z=z+.039
                    Y=frontcurve(X,Z,-19.12)[1]
                    hit(ray,GRILLE,(X,-29.19,Z),out,19.87,1,Y,.033,"solid neighbor to each true grille perforation")
    for n,(x,z) in ((FRONT,(-9.24,118.19)),(FRONT,(8.35,118.19))):
        if ray(n,(x+.14,-26.9,z+.21),out,15.3) is not None:raise ValueError("control not actually pierced in front plate")
    for x in (-10.17,10.45):
        if ray(REAR,(x+.14,27.18,118.75+.13),back,14.9) is not None:raise ValueError("rear connector opening closed")
    if ray("Mic_Actual_open_USB_C_bezel",(-10.04,26.83,118.),back,14.92) is not None:raise ValueError("USB open outline")
    hit(ray,"Mic_Separate_usb_tongue_in_a_hollow_socket",(-10.02,24.9,118.88),back,13.02,1,17.04,.03,"recessed tongue")
    hit(ray,"Mic_Monitor_jack_recessed_blind_socket_floor",(10.46,25.,118.91),back,14.7,1,13.69,.023,"real headphone jack depth")
    for x,z in ((.23,CZ+.18),(11.1,CZ-7.7),(-10.3,CZ+6.9)):
        hit(ray,CAPSULE,(x,-15.,z),out,13.8,1,-8.74,.017,"separate circular capsule diaphragm inside windscreen")
    for i in range(4):
        a=math.radians(45.+90.*i);x=17.5*math.cos(a);z=CZ+17.5*math.sin(a)
        hit(ray,"Mic_Separate_stretch_isolation_rubber_link_"+str(i+1),(x,-14.9,z),out,16.8,1,-7.1,.023,
            "independent actual suspension linkage between membrane and cage")
    # A few intersections validate the deployed over/under two layer screen, not just object presence.
    p=1.471
    for i,j in ((8,13),(12,15),(13,15),(14,15),(17,20),(20,21)):
        x=p*(i-13);z=CZ+p*(j-16)
        yh=frontcurve(x,z,-15.71+.188*((-1.)**(i+j))-.099)[1]
        yv=frontcurve(x,z,-15.71-.188*((-1.)**(i+j))-.099)[1]
        hit(ray,"Mic_Woven_true_horizontal_strand_"+str(j).zfill(2),(x,-22.,z),out,15.2,1,yh,.019,"actual first strand layer")
        hit(ray,"Mic_Woven_true_vertical_strand_"+str(i).zfill(2),(x,-22.,z),out,15.2,1,yv,.019,"alternated second strand layer")
    for s,n in ((1,"R"),(-1,"L")):
        hit(ray,n+"_Stepped_real_stand_horizontal_axle",(s*42.,.115,PZ+.159),(-s,0.,0.),19.,0,s*36.78,.024,
             "separate true horizontal swivel axle")
        if ray(n+"_Yoke_independent_neoprene_axis_isolation",(s*38.6,.1,PZ+.18),(-s,0.,0.),16.05) is not None:
            raise ValueError("neoprene bushing does not have a real axis bore")
    for items,n,s in ((FS,LEG_F,-1.),(RS,LEG_R,1.)):
        for word,x,z,d in items:
            for u,v,on in glyph(word,x,z,d):
                if (ray(n,(-s*u,s*23.5,v),(0.,-s,0.),12.) is not None)!=on:raise ValueError("body marking reversed")
    return {"true_integral_grille_holes":exposed,"woven_separate_strands":60,"capsule_diameter_mm":31.4,
            "separate_diaphragm_suspension_links":4,"motion_photo_tilt_degrees":abs(ALT),
            "physical_rear_recesses":2,"geometric_not_audio_or_device_claim":True}

def clearance(cam):
    lo=1000.
    for z,y in ((93.75,-16.),(93.75,16.),(95.44,-18.71),(95.44,17.98)):
        for a in range(-33,28):
            t=math.radians(a)
            z1=PZ+(z-PZ)*math.cos(t)+y*math.sin(t);lo=min(lo,z1-73.3)
    fx=max(abs(p[0]) for p in cam(FRONT)+cam(REAR))
    if lo<9.5 or 28.62-fx<3.35:raise ValueError("animated body too near fixed yoke")
    return [round(lo,4),round(28.62-fx,4)]

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={GRILLE:2-2*sum(active(i,j) for i in range(NX) for j in range(NY)),FRONT:-2,REAR:-2,HOOP:0,CAGE:0,
         "Mic_Actual_open_USB_C_bezel":0,"Mic_True_round_open_monitor_jack_body":0}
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
    def xyz(n):
        o=obs[n];return [tuple(1000.*x for x in o.matrix_world@v.co) for v in o.data.vertices]
    f["theoretical_tilt_lower_border_and_yoke_side_clearance_mm"]=clearance(xyz)
    return {"format":label,"passed":True,"parts":rows,"functional_geometry":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            sig,vs,sz=struct.unpack("<4sII",f.read(12));q,t=struct.unpack("<I4s",f.read(8))
            if sig!=b"glTF" or vs!=2 or sz!=p.stat().st_size or t!=b"JSON":raise ValueError("bad GLB container")
            j=json.loads(f.read(q))
        if len(j.get("meshes",[]))!=EXPECTED or any("TEXCOORD_0" not in k["attributes"] for m in j["meshes"] for k in m["primitives"]):
            raise ValueError("GLB actual parts or UVs lost")
    print("H071 QA "+json.dumps(d),flush=True)


def pose(sc,c,view):
    if view=="tilt":
        t=Matrix.Translation(Vector((0.,0.,PZ/1000.)))
        r=t@Matrix.Rotation(math.radians(ALT),4,"X")@t.inverted()
        for o in sc.objects:
            if o.name.startswith("Mic_"):o.matrix_world=r@o.matrix_world
    if view=="service":
        g=Matrix.Translation(Vector((.039,-.048,.02)))
        w=Matrix.Translation(Vector((.017,-.026,.01)))
        for o in sc.objects:
            if o.name.startswith("Mic_Woven_true_"):o.matrix_world=w@o.matrix_world
            elif o.name in (GRILLE,HOOP):o.matrix_world=g@o.matrix_world
    if view=="desk":
        pewter=mat("Photo only simulated USB connector metallic sleeve",.360,(.5,.41,.35),.76)[0]
        cocoa=mat("Photo only restrained rust colored soft cable",.681,(.194,.081,.066))[0]
        male=rounded(-14.28,-6.06,117.21,120.29,1.43)
        liner=rounded(-13.89,-6.45,117.676,119.824,1.03)
        n=len(male);v=[(x,y,z) for y in (15.49,23.66) for lp in (male,liner) for x,z in lp];f=[];uv=[]
        for i in range(n):
            j=(i+1)%n
            for q in ((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                      (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)):
                f.append(q);uv.append(((i/n,.0),((i+1)/n,.0),((i+1)/n,.9),(i/n,.9)))
        geom(c,"Photo only hollow keyed USB test sleeve",v,f,uv,pewter)
        rr(c,"Photo only fair USB cable boot", -10.17,118.75,5.49,2.54,1.86,19.43,37.04,cocoa,xz)
        path=((-10.17,34.7,118.75),(-10.,52.,117.88),(-7.6,74.,114.76),(-1.2,101.,103.71),
              (12.,132.,76.35),(32.,153.,43.53),(53.,172.,11.7),(70.,188.,2.68),
              (94.,199.,2.35),(121.,213.,2.31),(170.,243.,2.31))
        pipe(c,"Photo only USB cable draped over listening desk",path,1.92,cocoa,True,(0.,0.,1.))

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    c=collection("Photo only • home desktop recording",sc.collection);pose(sc,c,a.view)
    floor=mat("Photo only teal grey matte home desk",.827,(.122,.152,.153))[0]
    coat_rect(c,"Photo only receiving floor",-667.,667.,-596.,535.,-25.,-.11,floor,r=12.4,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.13 if a.view in ("hero","front","tilt","rear") else .88))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.23
    sc.world=bpy.data.worlds.new("Photo only • dim warm recording corner");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.535,.521,.478,1.)
    bg.inputs["Strength"].default_value=.325
    s=-1. if a.view in ("rear","desk") else 1.
    for n,p,w,ws,hs,col,look in (
        ("Natural warm left softbox",(-.183,-s*.256,.263),20.1,.167,.169,(1.,.833,.710),(0.,0.,.12)),
        ("Cool vertical haze through copper mesh",( .157,-s*.081,.192),9.8,.053,.171,(.798,.909,1.),(0.,0.,.162)),
        ("Inert capsule and yoke back shoulder",(-.119,s*.119,.288),12.65,.104,.144,(1.,.855,.729),(0.,0.,.137)),
        ("Quiet warm upper fill",(.014,-s*.191,.249),9.15,.128,.112,(.951,.948,.897),(0.,0.,.134))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((.176,-.313,.232),(0.,-.004,.102),.245),
           "front":((.031,-.31,.151),(0.,-.005,.105),.205),
           "weave":((.029,-.151,.203),(0.,-.016,.179),.091),
           "service":((.104,-.211,.265),(.016,-.02,.174),.151),
           "tilt":((.205,-.234,.203),(.001,.007,.104),.235),
           "rear":((-.141,.262,.207),(0.,.002,.103),.22),
           "pivot":((.144,-.087,.168),(.020,.0,.125),.113),
           "desk":((.159,.327,.243),(.023,.074,.109),.342)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
