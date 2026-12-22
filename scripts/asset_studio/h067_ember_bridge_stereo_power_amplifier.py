"""H067 • Ember Bridge original home stereo power amplifier.
The product is a dimensioned appearance asset, not a schematic or performance claim.
Functional references only (no copying): Yamaha A-S301 input controls and speaker
connections; Fosi ZA3 support on passive-speaker terminals and external DC power:
https://usa.yamaha.com/audio/home-audio/products/hifi-components/a-s301/
https://support.fosiaudio.com/products/za3
Real pulse-meter bezels, three-source indicator positions, two separate fin
banks with open air passages, and four genuinely recessed speaker terminations.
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

ID="H067"
REFS=("https://usa.yamaha.com/audio/home-audio/products/hifi-components/a-s301/",
      "https://support.fosiaudio.com/products/za3")
FRONT="Warm_graphite_fascia_with_five_physical_openings"
REAR="Rear_plate_with_four_output_four_signal_and_one_DC_openings"
METER=((-57.4,"L"),(2.6,"R"))
POSTS=((-83.5,"L_POS",True),(-60.25,"L_NEG",False),(59.8,"R_POS",True),(83.05,"R_NEG",False))
RCA=((-34.2,True),(-20.2,False),(5.6,True),(19.6,False))
VX=tuple(14.+9.8*i for i in range(9))
SEL=(48.25,29.25);VOL=(98.3,46.65)
ANGLES=(-43.,0.,43.)
HEAT="Monolithic_continuous_fin_bank_";VENT="True_open_nine_slot_top_cover_"
INK_F="Front_Ember_Bridge_legends_in_normal_orientation"
INK_R="Rear_stereo_binding_post_and_input_labels_normal_orientation"
SRC_MARK="Independent_source_index_moving_with_selector"
SRC_LED="Independent_source_status_pin_"
NFIN=9
EXPECTED=116
FONT={
"A":"01110/10001/10001/11111/10001/10001/10001","B":"11110/10001/10001/11110/10001/10001/11110",
"C":"01111/10000/10000/10000/10000/10000/01111","D":"11110/10001/10001/10001/10001/10001/11110",
"E":"11111/10000/10000/11110/10000/10000/11111","G":"01111/10000/10000/10111/10001/10001/01111",
"I":"11111/00100/00100/00100/00100/00100/11111","L":"10000/10000/10000/10000/10000/10000/11111",
"K":"10001/10010/10100/11000/10100/10010/10001","M":"10001/11011/10101/10101/10001/10001/10001","N":"10001/11001/10101/10011/10001/10001/10001",
"O":"01110/10001/10001/10001/10001/10001/01110","P":"11110/10001/10001/11110/10000/10000/10000",
"R":"11110/10001/10001/11110/10100/10010/10001","S":"01111/10000/10000/01110/00001/00001/11110",
"T":"11111/00100/00100/00100/00100/00100/00100","U":"10001/10001/10001/10001/10001/10001/01110",
"V":"10001/10001/10001/10001/10001/01010/00100","W":"10001/10001/10001/10101/10101/11011/10001",
"+":"00000/00100/00100/11111/00100/00100/00000","-":"00000/00000/00000/11111/00000/00000/00000",
" ":"00000/00000/00000/00000/00000/00000/00000"}
FS=(("EMBER BRIDGE",-105.5,29.45,.72),("STEREO",-105.4,22.96,.49),("POWER",-122.4,33.35,.52),
    ("VOLUME",86.3,20.7,.69),("L",-77.,39.32,.45),("R",-16.75,39.32,.45))
RS=(("SPEAKERS",-97.,59.25,.67),("R +", -88.2,23.25,.51),("R -",-64.4,23.25,.51),
    ("L -",55.6,23.25,.51),("L +",79.4,23.25,.51),("LINE", -19.15,62.15,.52),
    ("CD",21.23,62.15,.52),("DC", -40.25,23.25,.50))
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","face","line","rear","wired","fins","service"),default="hero")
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
def radial(x,z,r,a):
    t=math.radians(a);return x+r*math.sin(t),z+r*math.cos(t)
def hand(x,z,d0,d1,a,w0,w1):
    u,v=radial(x,z,d0,a);f,g=radial(x,z,d1,a)
    t=math.radians(a);A=math.cos(t);B=-math.sin(t)
    return [(u+w0*A,v+w0*B),(f+w1*A,g+w1*B),(f-w1*A,g-w1*B),(u-w0*A,v-w0*B)]

def lathe(c,n,X,Z,p,m,knurl=(),seg=112):
    vv=[];ff=[];uv=[]
    for j,(r,y) in enumerate(p):
        for i in range(seg):
            a=i*math.tau/seg;kr=r+(0.28*(.5+.5*math.cos(28*a)) if j in knurl else 0.)
            vv.append((X+kr*math.cos(a),y,Z+kr*math.sin(a)))
    for j in range(len(p)):
        u=(j+1)%len(p)
        for i in range(seg):
            k=(i+1)%seg
            ff.append((j*seg+i,j*seg+k,u*seg+k,u*seg+i))
            uv.append(((i/seg,j/len(p)),((i+1)/seg,j/len(p)),((i+1)/seg,(j+1)/len(p)),(i/seg,(j+1)/len(p))))
    return geom(c,n,vv,ff,uv,m)


def shell(c,m):
    graphite,wood,trim,dark,ivory,amber,red,black,brass,pcb,lens,tin=m
    rr(c,"Rolled_lower_metal_pan",0.,0.,130.,88.55,6.4,8.9,11.25,graphite)
    rr(c,"Walnut_oiled_top_front_brow_with_soft_return",0.,-60.93,130.,29.72,7.55,75.52,80.32,wood)
    rr(c,"Walnut_oiled_front_edge_below_fascia",0.,-.5,128.1,5.1,4.3,-93.,-88.9,wood,
       lambda x,z,y:(x,y,z+15.34))
    rr(c,"Rear_top_structural_end_fold",0.,80.33,129.75,10.07,6.08,75.52,78.68,graphite)
    rr(c,"Longitudinal_center_top_cover_spine",0.,15.63,8.05,54.86,4.45,75.55,78.68,graphite)
    for s,n in ((1,"R"),(-1,"L")):
        rr(c,n+"_Long_graphite_side_enclosure_with_brushed_side_surface",-.45,43.62,89.8,33.84,7.11,
           127.45,130.11,graphite,lambda y,z,x:(s*x,y,z))
        rr(c,n+"_Shallow_copper_side_seam",-.12,18.62,86.2,.52,.32,130.09,130.25,trim,
           lambda y,z,x:(s*x,y,z))
        rr(c,n+"_Top_graphite_spine_side_return",s*115.3,13.72,12.38,55.16,6.03,75.52,78.68,graphite)
        holes=[(x,1.12,1.56,2.58,1.5) for x in VX]
        bounds=[7.92]+[(a+b)*.5 for a,b in zip(VX,VX[1:])]+[103.07]
        geom(c,VENT+n,*skin(bounds,holes,75.54,78.69,(-2.78,5.84),20),graphite,
             lambda x,y,z:(s*x,12.*y,z))
    for k,(x,y) in enumerate(((-99.,-62.),(99.,-62.),(-99.,59.5),(99.,59.5))):
        disc(c,"Foot_"+str(k)+"_isolating_closed_rubber_base",x,y,.0,6.75,12.8,0.,dark,fn=None)
        disc(c,"Foot_"+str(k)+"_separate_machined_mount_cup",x,y,6.63,9.11,13.35,4.,trim,fn=None)
    front=((-111.,47.,5.6,5.6,5.55),(-57.4,54.4,24.55,12.42,3.08),(2.6,54.4,24.55,12.42,3.08),
           (SEL[0],SEL[1],6.75,6.75,6.68),(VOL[0],VOL[1],8.6,8.6,8.53))
    edges=(-128.,-87.8,-27.4,32.,68.,128.)
    geom(c,FRONT,*skin(edges,front,-91.8,-87.53,(19.4,76.1),24),graphite,xz)
    ports=[(x,38.12,5.96,5.96,5.9) for x,_,_ in POSTS]
    ports.extend((x,49.4,4.83,4.83,4.77) for x,_ in RCA);ports.append((36.1,38.12,6.15,6.15,6.1))
    ports.sort()
    edges=[-128.2]+[(a[0]+b[0])*.5 for a,b in zip(ports,ports[1:])]+[128.2]
    geom(c,REAR,*skin(edges,ports,87.51,91.85,(12.3,76.34),20),dark,xz)
    for s in (-1,1):
        for z in (23.9,68.3):
            x=s*120.25
            disc(c,("Right" if s==1 else "Left")+"_rear_flush_service_screw_"+str(z),x,z,91.8,92.27,2.38,0.,tin)
            rr(c,("Right" if s==1 else "Left")+"_rear_screw_dark_drive_"+str(z),x,z,1.61,.285,.19,92.25,92.45,dark)

def meter(c,n,X,m):
    graphite,wood,trim,dark,ivory,amber,red,black,brass,pcb,lens,tin=m
    Z=54.4
    geom(c,n+"_Brushed_copper_pulse_meter_open_bezel",*skin((X-25.2,X+25.2),[(X,Z,22.64,10.68,2.31)],
         -92.25,-89.72,(Z-13.05,Z+13.05),24),trim,xz)
    rr(c,n+"_Actual_recessed_amber_tinted_meter_cover",X,Z,22.56,10.61,2.25,-89.59,-88.26,lens,xz)
    rr(c,n+"_Original_warm_analog_meter_scale_card",X,Z,23.2,11.37,2.12,-85.13,-84.52,ivory,xz)
    all_ticks=[];danger=[]
    for k in range(15):
        a=(k-7)*6.
        q=hand(X,43.88,17.28 if k%2 else 16.05,19.22,a,.228 if k%2 else .31,.226 if k%2 else .30)
        (danger if k>10 else all_ticks).append(q)
    combine(c,n+"_Fifteen_real_scale_ticks_black_group",all_ticks,-85.34,-85.11,black)
    combine(c,n+"_Fifteen_real_scale_ticks_coral_group",danger,-85.36,-85.13,red)
    a=-17.6 if n=="L" else 11.7
    pivot=(X,46.31)
    combine(c,n+"_Independent_tapered_analog_meter_needle",[hand(*pivot,.58,14.37,a,.43,.15)],-86.47,-85.58,red)
    disc(c,n+"_Physical_analog_meter_pivot",*pivot,-87.09,-85.48,1.46,0.,brass)

def controls(c,m):
    graphite,wood,trim,dark,ivory,amber,red,black,brass,pcb,lens,tin=m
    for x,n in METER:meter(c,n,x,m)
    for n,(x,z),r in (("Source",SEL,5.95),("Volume",VOL,8.07)):
        disc(c,n+"_true_front_shaft_through_fascia",x,z,-99.47,-84.7,r-2.9,0.,tin)
        disc(c,n+"_separate_fixed_anti_rattle_bushing",x,z,-92.28,-86.88,r,r-2.86,black)
    lathe(c,"Selector_inert_switch_thumbknob",*SEL,((3.29,-92.8),(10.15,-92.8),(11.26,-93.95),(11.26,-102.29),
          (10.48,-103.48),(9.82,-103.48)),trim,(2,3))
    disc(c,"Selector_recessed_front_medallion",*SEL,-103.38,-102.53,9.76,0.,graphite)
    combine(c,SRC_MARK,[hand(*SEL,5.05,9.16,ANGLES[0],.45,.49)],-103.71,-103.46,ivory)
    lathe(c,"Volume_knob_grip_with_real_machined_knurl",*VOL,((5.16,-93.6),(16.28,-93.6),(18.24,-95.12),(18.24,-104.15),
          (16.43,-105.88),(16.12,-105.88)),trim,(2,3))
    disc(c,"Volume_recessed_concentric_front_cap",*VOL,-105.85,-105.22,16.05,0.,graphite)
    combine(c,"Volume_real_reference_tick",[hand(*VOL,10.7,15.1,-27.,.36,.42)],-106.05,-105.82,ivory)
    for k,(word,deg) in enumerate(zip(("CD","LINE","MUTE"),ANGLES)):
        x,z=radial(*SEL,15.98,deg)
        disc(c,SRC_LED+word,x,z,-92.47,-91.65,.97,0.,amber if k==0 else dark)
    write(c,"Printed_three_selector_options",(("CD",33.9,47.9,.43),("LINE",42.9,53.79,.45),("MUTE",57.3,47.9,.435)),
          -92.02,-91.72,ivory)
    disc(c,"Front_power_switch_open_mount_collar",-111.,47.,-93.05,-88.57,5.54,3.89,trim)
    disc(c,"Independent_pressable_brown_power_button",-111.,47.,-93.92,-88.65,3.84,0.,graphite)
    disc(c,"Warm_status_lamp_below_power_button",-111.,36.61,-92.48,-91.65,.88,0.,amber)
    write(c,INK_F,FS,-92.035,-91.76,ivory)
    write(c,INK_R,RS,91.81,92.087,ivory,rev)

def rear(c,m):
    graphite,wood,trim,dark,ivory,amber,red,black,brass,pcb,lens,tin=m
    zz=38.12
    for x,n,w in POSTS:
        disc(c,n+"_isolated_rear_mount_collar",x,zz,88.27,94.12,7.14,4.63,red if w else black)
        lathe(c,n+"_actual_blind_banana_binding_post_bore",x,zz,
              ((2.137,97.78),(2.137,105.85),(2.38,106.36),(5.82,106.36),
               (7.26,104.86),(7.26,97.45),(5.23,95.95),(3.55,92.43),(2.137,92.43)),brass,(4,5))
        disc(c,n+"_blind_contact_socket_floor",x,zz,97.61,97.95,2.235,0.,brass)
    for k,(x,w) in enumerate(RCA):
        n="Separate_RCA_"+str(k+1);z=49.4
        disc(c,n+"_insulated_color_ring",x,z,87.52,94.4,5.4,3.98,red if w else ivory)
        lathe(c,n+"_open_cylindrical_ground_contact",x,z,((3.02,91.1),(3.02,97.65),(3.19,98.12),(4.02,98.12),
              (4.3,97.7),(4.3,92.0),(3.84,91.1)),tin)
        disc(c,n+"_physically_bored_center_signal_contact",x,z,90.48,97.10,1.61,.815,brass)
        disc(c,n+"_internal_insulator_visible_only_in_depth",x,z,90.7,92.12,3.29,1.65,black)
    x=36.1
    disc(c,"Recessed_DC_input_hollow_socket_housing",x,zz,87.89,94.45,6.07,3.05,black)
    disc(c,"DC_hollow_socket_real_inner_lip",x,zz,89.25,94.16,3.07,2.39,tin)
    disc(c,"DC_separate_center_pin_sets_annular_socket",x,zz,89.23,92.69,.805,0.,brass)
    disc(c,"DC_rear_termination_of_blind_bore",x,zz,88.9,89.46,3.11,0.,black)

def banks(c,m):
    graphite,wood,trim,dark,ivory,amber,red,black,brass,pcb,lens,tin=m
    for s,n in ((1,"R"),(-1,"L")):
        q=[(10.93,29.3),(102.9,29.3),(102.9,35.1)]
        for j in reversed(range(NFIN)):
            x=18.9+9.8*j
            z=68.48-.17*(j in (0,NFIN-1))
            q.extend([(x+1.65,35.1),(x+1.65,z-.85),(x+1.1,z),(x-1.1,z),(x-1.65,z-.85),(x-1.65,35.1)])
        q.append((10.93,35.1))
        geom(c,HEAT+n,*blank(q,flat(-14.8),flat(66.61)),trim,lambda x,z,y:(s*x,y,z))
        rr(c,n+"_Illustrative_independent_amplifier_module_substrate",s*56.5,26.45,54.6,43.25,3.2,25.55,27.15,pcb)
        rr(c,n+"_Heat_transfer_mount_bar_below_bank",s*56.35,25.85,47.8,35.4,2.38,27.08,29.4,graphite)
        for x in (s*33.2,s*77.8):
            disc(c,n+"_Visible_module_mount_head_"+str(x),x,68.9,27.1,29.2,2.69,0.,tin,fn=None)
    rr(c,"Illustrative_front_level_balance_module_not_an_electronics_design",0.,-58.82,104.17,23.5,5.8,22.7,24.1,pcb)
    rr(c,"Separate_front_bridge_under_two_meters",-.8,-62.34,111.4,9.4,4.,33.7,36.22,graphite)
    for k,(x,y) in enumerate(((-49.,-49.),(-20.,-49.),(22.,-49.),(51.2,-49.))):
        disc(c,"Illustrative_opaque_component_can_"+str(k),x,y,24.09,52.8 if k%2==0 else 50.1,10.95,0.,graphite,fn=None)
        disc(c,"Illustrative_can_insulating_top_"+str(k),x,y,52.78 if k%2==0 else 50.08,53.14 if k%2==0 else 50.44,10.11,0.,tin,fn=None)


def pbr(n=1024):
    r=np.random.default_rng(671101);k=np.arange(n,dtype=np.float32)/n
    u=k[None,:];v=k[:,None];a=lattice(r,38,n);b=lattice(r,211,n)
    z=v+.047*np.sin(u*math.tau+.27)+.013*np.sin(3.*u*math.tau+.81)+.0025*a
    w=(.5+.5*np.sin(math.tau*(45.*z+.46*np.sin(7.*math.tau*z))))**4
    p=(.5+.5*np.sin(math.tau*(149.*z+.41*np.sin(5.*math.tau*z))))**9
    col=(1.+.058*a+.052*w-.15*p+.025*b)[...,None]*np.array((.469,.283,.179),dtype=np.float32)
    h=.069*w-.107*p+.022*b
    dx=.17*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))
    dy=.17*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    z=np.sqrt(1.+dx*dx+dy*dy)
    return col,np.stack((.5-.5*dx/z,.5+.5*dy/z,.5+.5/z),axis=-1)

def materials(out):
    graphite=mat("H067 cinder warm bronzed graphite exterior",.398,(.114,.091,.078),.73)[0]
    wood,b=mat("H067 fumed walnut with original baked longline grain",.49,(.194,.107,.059))
    nt=wood.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h067_original_",dir=out) as d:
        for k,x in zip(("BaseColor","Normal"),pbr()):
            p=Path(d)/("H067_walnut_"+k+".png");png(p,x)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H067 walnut "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im;maps.append(t)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap";nn.inputs["Strength"].default_value=.68
    nt.links.new(maps[1].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs["Normal"],b.inputs["Normal"])
    trim=mat("H067 red-bronze anodized grip and radiating banks",.402,(.35,.173,.092),.68)[0]
    dark=mat("H067 soft charcoal elastomer",.678,(.049,.039,.034),.04)[0]
    ivory=mat("H067 warm pale biscuit printed ceramic/resin",.583,(.768,.637,.395),.08)[0]
    amber,ab=mat("H067 subdued amber status pebbles",.329,(.89,.401,.083),.11)
    ab.inputs["Emission Color"].default_value=(1.,.26,.027,1.);ab.inputs["Emission Strength"].default_value=.24
    red=mat("H067 clay red pointer and output insulation",.426,(.503,.113,.074),.06)[0]
    black=mat("H067 near black contact insulation and tick ink",.524,(.033,.024,.023),.09)[0]
    brass=mat("H067 burnished pale brass contact metal",.335,(.682,.469,.225),.82)[0]
    pcb=mat("H067 non-schematic cocoa olive substrate",.62,(.117,.142,.097),.23)[0]
    lens,b=mat("H067 clear warm-tinted meter window",.134,(.894,.72,.511))
    b.inputs["Transmission Weight"].default_value=.91;b.inputs["IOR"].default_value=1.46
    tin=mat("H067 smoked champagne plated hardware",.338,(.48,.411,.32),.77)[0]
    return graphite,wood,trim,dark,ivory,amber,red,black,brass,pcb,lens,tin

def product(c,m):
    shell(collection("01 • Filled wall thickness enclosure, feet and vents",c),m)
    controls(collection("02 • Independent selector, dual analog meters and visible controls",c),m)
    rear(collection("03 • Two line inputs, separate external power bore and four speaker terminals",c),m)
    banks(collection("04 • Enclosed geometric twin heat sinks and support hardware",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H067 Ember Bridge • original standalone stereo power amplifier",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original visual amplifier. Connection fit and cooling geometry only. No circuit, temperature, sound or operating spec."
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





def hit(ray,n,p,d,lim,axis,expected,tol,why):
    q=ray(n,p,d,lim)
    if q is None:raise ValueError(n+" "+why+" target surface missed")
    close(q[axis],expected,tol,n+" "+why)
    return q

def inspect_geometry(ray):
    down=(0.,0.,-1.);back=(0.,-1.,0.);front=(0.,1.,0.)
    fin_clear=[]
    for s,n in ((1,"R"),(-1,"L")):
        for j,u in enumerate(VX):
            x=s*(u+.21)
            if ray(VENT+n,(x,18.24,87.),down,22.) is not None:
                raise ValueError("geometrically closed top cooling slot")
            hit(ray,VENT+n,(s*(u+3.5),18.24,87.),down,12.,2,78.69,.013,"witness top cover land")
            hit(ray,HEAT+n,(x,18.24,86.),down,61.,2,35.10,.017,"unobstructed clearance to heat sink base")
            q=hit(ray,HEAT+n,(s*(18.9+9.8*j+.12),18.24,86.),down,22.,2,
                  68.48-.17*(j in (0,NFIN-1)),.013,"integral fin crest")
            fin_clear.append(78.69-q[2])
    for x,n,p in POSTS:
        zz=38.12;inner=n+"_actual_blind_banana_binding_post_bore"
        for dx,dz in ((.17,.1),(2.,.0),(-2.,.0),(0.,2.),(0.,-2.)):
            if ray(inner,(x+dx,115.,zz+dz),back,15.) is not None:
                raise ValueError(n+" 4mm plug envelope obstructed")
        q=hit(ray,inner,(x+.29,102.8,zz),(1.,0.,0.),8.,0,x+2.137,.018,"true 4.274mm bore diameter")
        hit(ray,n+"_blind_contact_socket_floor",(x+.19,113.,zz+.1),back,22.,1,97.95,.026,"blind bore seating stop")
        if ray(REAR,(x+.13,94.51,zz+.19),back,9.) is not None:raise ValueError("not an actual rear panel opening")
    for k,(x,v) in enumerate(RCA):
        z=49.4;n="Separate_RCA_"+str(k+1)
        for g,dx in (("_open_cylindrical_ground_contact",2.81),("_physically_bored_center_signal_contact",.48)):
            if ray(n+g,(x+dx,105.,z+.09),back,16.) is not None:
                raise ValueError(n+" false recess")
        if ray(REAR,(x+.11,96.,z+.12),back,10.) is not None:raise ValueError("blocked outer RCA plate")
    X=36.1;z=38.12
    if ray(REAR,(X+.16,95.,z+.2),back,10.) is not None:raise ValueError("sham DC panel hole")
    hit(ray,"DC_separate_center_pin_sets_annular_socket",(X+.12,98.,z+.13),back,8.,1,92.69,.04,"real pin apart from socket")
    for name,dx,dz,will in (("DC_hollow_socket_real_inner_lip",1.36,.13,False),
                           ("DC_hollow_socket_real_inner_lip",2.7,.07,True)):
        if (ray(name,(X+dx,97.,z+dz),back,10.) is not None)!=will:raise ValueError("DC annulus")
    for x,n in METER:
        if ray(FRONT,(x+.19,-101.12,54.63),front,16.) is not None:
            raise ValueError(n+" meter fascia hole blocked")
        hit(ray,n+"_Actual_recessed_amber_tinted_meter_cover",(x+.18,-97.12,53.44),front,11.,1,-89.59,.023,"separate cover recessed from fascia")
        hit(ray,n+"_Original_warm_analog_meter_scale_card",(x+3.8,-96.6,50.35),front,16.,1,-85.13,.022,"independent analog scale card")
        a=-17.6 if n=="L" else 11.7
        u,w=radial(x,46.31,9.23,a)
        hit(ray,n+"_Independent_tapered_analog_meter_needle",(u,-93.,w),front,12.,1,-86.47,.018,"real gauge needle")
    for x,z in (SEL,VOL):
        if ray(FRONT,(x+.17,-101.18,z+.13),front,16.) is not None:
            raise ValueError("rotation shaft's fascia passage is covered")
    u,w=radial(*SEL,7.15,ANGLES[0]);hit(ray,SRC_MARK,(u,-107.2,w),front,11.,1,-103.71,.018,"visible movable selector index")
    for k,name in enumerate(("CD","LINE","MUTE")):
        u,w=radial(*SEL,15.98,ANGLES[k])
        hit(ray,SRC_LED+name,(u,-98.62,w),front,12.,1,-92.47,.022,"physical fixed state lens")
    for items,name,side in ((FS,INK_F,-1.),(RS,INK_R,1.)):
        for word,x,z,d in items:
            for u,w,b in glyph(word,x,z,d):
                q=ray(name,(-side*u,side*99.2,w),(0.,-side,0.),13.0)
                if (q is not None)!=b:raise ValueError(name+" reversed or not physically printed: "+word)
    return {"open_top_cooling_slots":18,"monolithic_fin_channels":18,"fin_crest_below_panel_top_mm":
            [round(min(fin_clear),3),round(max(fin_clear),3)],"true_blind_banana_bores":4,"bore_nominal_ID_mm":4.274,
            "connector_contact_radial_clearance_mm":.137,"two_recessed_analog_gauges":True,
            "three_independent_input_states":["CD","LINE","MUTE"],"right_reading_fascia_and_rear":True}

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={FRONT:-8,REAR:-16,VENT+"L":-16,VENT+"R":-16,HEAT+"L":2,HEAT+"R":2}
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
    return {"format":label,"passed":True,"parts":rows,"real_visual_geometry":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB container")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("images",[]))!=2:
            raise ValueError("actual separately exported parts and original color/normal wood maps")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UVs missing")
        if any("bufferView" not in im for im in q["images"]):raise ValueError("texture not packed")
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q["materials"]]
        if sum(x>.8 for x in trs)!=1:raise ValueError("meter glass transmission")
        d["embedded_original_wood_maps"]=2
    print("H067 QA "+json.dumps(d),flush=True)


def stage(sc,view):
    c=collection("Photo only • warm analog listening shelf",sc.collection)
    floor=mat("Photo only dark desaturated taupe studio matte desktop",.801,(.193,.161,.137))[0]
    coat_rect(c,"Photo only limitless camera floor", -872.,872.,-721.,681.,-25.,-.14,floor,r=12.5,ed=0.)
    if view=="line":
        q=Matrix.Translation(Vector((SEL[0]/1000.,0.,SEL[1]/1000.)))
        r=q@Matrix.Rotation(math.radians(43.),4,"Y")@q.inverted()
        for n in (SRC_MARK,"Selector_inert_switch_thumbknob","Selector_recessed_front_medallion"):
            o=sc.objects[n];o.matrix_world=r@o.matrix_world
        off=sc.objects[SRC_LED+"LINE"].data.materials[0];on=sc.objects[SRC_LED+"CD"].data.materials[0]
        sc.objects[SRC_LED+"LINE"].data.materials[0]=on;sc.objects[SRC_LED+"CD"].data.materials[0]=off
        bpy.context.view_layer.update()
        x,z=radial(*SEL,7.15,ANGLES[1])
        if cast(sc.objects[SRC_MARK],(x,-108.2,z),(0.,1.,0.),11.) is None:
            raise ValueError("supplemental LINE shot selection was not rotated to its physical index")
    if view=="service":
        lift=Matrix.Translation(Vector((.0,.027,.043)))
        for o in sc.objects:
            if o.name.startswith(VENT) or o.name in {"Walnut_oiled_top_front_brow_with_soft_return",
                 "Rear_top_structural_end_fold","Longitudinal_center_top_cover_spine"} or o.name.endswith("_Top_graphite_spine_side_return"):
                o.matrix_world=lift@o.matrix_world
    if view=="wired":
        metal=mat("Photo only subdued gold 4mm plug",.376,(.564,.382,.213),.77)[0]
        for x,n,hot in POSTS[2:]:
            zz=38.12;label="Photo only "+n
            hue=(.35,.104,.074) if hot else (.075,.067,.058)
            plug=mat(label+" warm fabric cable sheath",.67,hue,.04)[0]
            disc(c,label+" geometric 4mm test pin",x,zz,98.76,110.78,2.0,0.,metal)
            disc(c,label+" separate plug body",x,zz,106.49,125.05,4.6,0.,plug)
            direction=-1. if hot else 1.
            path=((x,121.21,zz),(x+.35*direction,134.,zz-.83),(x+2.65*direction,152.,zz-4.7),
                  (x+6.81*direction,173.,zz-11.9),(x+13.1*direction,200.,zz-24.25),
                  (x+23.5*direction,220.,4.5),(x+42.7*direction,241.,2.34),
                  (x+76.46*direction,258.,2.34),(x+119.*direction,274.,2.34))
            pipe(c,label+" cable drapes down to desk",path,1.84,plug,True,(0.,0.,1.))

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.93 if a.view in ("fins","service") else .72))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.21
    sc.world=bpy.data.worlds.new("Photo only • warm muted listening-room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.521,.506,.487,1.)
    bg.inputs["Strength"].default_value=.31
    rear=a.view in ("rear","wired");s=-1. if rear else 1.
    for label,p,w,ws,hs,col,look in (
        ("Wide warm shape key",(-.263,-s*.295,.306),24.9,.273,.182,(1.,.861,.725),(0.,-s*.055,.037)),
        ("Narrow cool fin and connector rake",(.263,-s*.107,.145),13.5,.094,.194,(.813,.902,1.),(.029,s*.019,.043)),
        ("Small brushed-metal shoulder stripe",(-.073,s*.237,.194),13.8,.154,.074,(1.,.874,.789),(.002,s*.034,.061)),
        ("Soft high front room bounce",(.044,-s*.211,.359),9.85,.234,.223,(.964,.954,.914),(0.,-s*.047,.028))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((.283,-.429,.234),(0.,-.009,.037),.387),
           "face":((.053,-.409,.116),(0.,-.087,.051),.292),
           "line":((.138,-.323,.117),(.032,-.09,.044),.191),
           "rear":((-.169,.432,.173),(0.,.079,.044),.349),
           "wired":((.213,.403,.177),(.059,.109,.044),.193),
           "fins":((-.077,.104,.459),(0.,.019,.070),.279),
           "service":((.237,-.317,.451),(0.,.017,.079),.354)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
