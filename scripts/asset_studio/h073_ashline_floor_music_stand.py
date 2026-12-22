"""H073 • Ashline original two-page floor music stand.
Functional references, not a replica: Manhasset lever-tilt music desk,
K&M center-post stand, and Hercules page retainer.
https://manhasset-specialty.com/blog/model-48-49-50-and-54-symphony-music-stand-instructions/
https://www.k-m.de/en/music-stands-with-collapsible-desk/10065-music-stand-black
https://www.herculesstands.com/products/music-stand/stands/bs418b-plus
Real geometric motions, no strength certification. Sheet music is scenery.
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

ID="H073"
REFS=("https://manhasset-specialty.com/blog/model-48-49-50-and-54-symphony-music-stand-instructions/",
      "https://www.k-m.de/en/music-stands-with-collapsible-desk/10065-music-stand-black",
      "https://www.herculesstands.com/products/music-stand/stands/bs418b-plus")
PZ=1051.8;PA=16.;HIGH=158.;FA=30.
TOP_TUBE=759.4;BOT_RISER=467.9
FN=25.4;FZ=-131.9
FEET=((90.,"Rear"),(210.,"Left"),(330.,"Right"))
LX=177.8;CV=-113.83;CN=70.79
PANEL="Desk_Ash_panel_with_three_real_reading_lancets"
LEDGE="Desk_Continuous_folded_score_ledge_and_rolled_lip"
BOTTOM="True_hollow_lower_stand_post"
INNER="Upper_sliding_stand_riser"
EXPECTED=77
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
CAPTION=(("ASHLINE",156.3,176.78,.821),)
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","loaded","raised","side","stage","feet","clamp","pageflip"),default="hero")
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









def deskframe(x,v,n,a=PA,H=0.):
    t=math.radians(a);s=math.sin(t);c=math.cos(t)
    return x,s*v-c*n,PZ+H+c*v+s*n
def legframe(a):
    t=math.radians(a);u=math.cos(t);v=math.sin(t)
    return lambda r,s,z:(u*r-v*s,v*r+u*s,z)

def base(c,m):
    ash,olive,bronze,graphite,steel,pad,rubber,ivory=m
    disc(c,BOTTOM,0.,0.,142.4,TOP_TUBE,16.19,13.24,olive,fn=None)
    disc(c,"True_internal_blind_riser_stop",0.,0.,139.2,143.14,13.22,0.,graphite,fn=None)
    disc(c,INNER,0.,0.,BOT_RISER,1041.34,12.96,0.,steel,fn=None)
    disc(c,"Separate_centering_plastic_bushing_at_post",0.,0.,749.91,762.85,16.35,13.25,pad,fn=None)
    a=math.radians(12.1);w=math.radians(339.8)
    q=[(r*math.cos(a+w*i/84),r*math.sin(a+w*i/84)) for r,I in ((24.4,range(85)),(15.86,reversed(range(85)))) for i in I]
    geom(c,"True_split_bronze_height_lock_collar",*blank(q,flat(742.55),flat(767.13)),bronze)
    rr(c,"Rear_knuckle_boss_for_height_lock",20.73,1.84,6.91,9.84,3.05,747.31,764.47,bronze)
    disc(c,"Height_lock_crosses_the_split_collar",21.65,754.45,-15.51,11.51,2.93,0.,steel)
    rr(c,"Dark_adjustment_shoulder_knob",21.65,754.45,8.67,5.25,3.01,-19.68,-13.59,graphite,xz)
    disc(c,"Dark_three_leg_hub_around_center_post",0.,0.,147.11,193.23,22.71,15.88,olive,fn=None)
    disc(c,"Bronze_hub_upper_collar",0.,0.,190.56,196.58,22.88,15.96,bronze,fn=None)
    disc(c,"Triangular_spreader_slip_collar",0.,0.,222.95,245.12,20.23,16.23,olive,fn=None)
    disc(c,"Raised_lower_end_collar",0.,0.,137.72,149.26,18.99,12.37,graphite,fn=None)
    for a,n in FEET:
        at=legframe(a);pose=lambda r,z,s:at(r,s,z)
        Q=((30.4,180.3),(33.0,188.5),(42.79,189.25),(124.18,144.54),(246.3,77.14),(332.4,29.33),
           (352.42,22.51),(355.41,17.44),(352.18,11.69),(338.5,11.12),(238.12,64.78),
           (117.82,131.9),(42.82,171.47),(34.93,173.12))
        geom(c,n+"_Independent_stained_ash_raked_tripod_leg",*blank(Q,flat(-13.22),flat(13.22)),ash,pose)
        rr(c,n+"_Separate_elliptic_silicone_foot_shoe",349.32,0.,20.35,10.83,6.17,0.,17.76,rubber,at)
        rr(c,n+"_Brushed_olive_foot_band",348.82,0.,18.51,10.38,5.96,12.76,19.08,olive,at)
        rr(c,n+"_Mounted_leg_hinge_cheeks",26.35,179.12,12.10,11.31,3.18,-17.21,17.21,olive,pose)
        disc(c,n+"_Physical_leg_axle_crosses_hub",37.14,181.81,-19.08,19.08,3.64,0.,steel,pose)
        for sign in (-1,1):
            v=sign*17.89
            disc(c,n+"_Flat_axle_cap_"+str(sign),37.14,181.81,v-1.53,v+1.53,6.29,2.97,bronze,pose)
        rr(c,n+"_Captured_steel_spreader_mount",171.8,114.38,6.82,5.2,2.5,-14.81,14.81,olive,pose)
        disc(c,n+"_Spreader_endpoint_pin",171.8,114.38,-16.08,16.08,2.83,0.,steel,pose)
        pts=[at(*p) for p in ((19.13,0.,234.23),(47.42,0.,213.19),(92.15,0.,177.28),(130.81,0.,145.41),(171.8,0.,114.38))]
        pipe(c,n+"_Bronze_brace_under_ash_leg",pts,4.25,bronze,False,(0.,0.,1.))
    disc(c,"Riser_housing_at_fixed_clevis_plinth",0.,0.,1035.42,1047.23,15.4,7.82,olive,fn=None)
    rr(c,"Fixed_clevis_base",0.,1047.23,15.58,6.82,3.44,-11.38,13.52,olive,xz)
    ax=lambda y,z,x:(x,y,z)
    for s,n in ((-1.,"L"),(1.,"R")):
        a,b=sorted((s*13.15,s*19.64))
        geom(c,n+"_True_open_clevis_side_bearing",*skin((-11.48,11.48),[(0.,PZ,4.82,4.82,4.78)],
             a,b,(PZ-9.4,PZ+9.4),24),olive,ax)
        a,b=sorted((s*19.57,s*22.61))
        disc(c,n+"_Outer_brass_axis_anti_shake_shoulder",0.,PZ,a,b,7.11,4.78,bronze,ax)
    disc(c,"Fixed_through_transverse_sound_desk_pivot_axle",0.,PZ,-24.54,24.54,4.65,0.,steel,ax)
    disc(c,"Right_angled_thumb_wheel_for_the_desk_pitch",0.,PZ,22.13,27.97,13.88,4.70,bronze,ax)
    disc(c,"Rubber_wheel_press_disk_textured_rim",0.,PZ,26.8,29.16,11.17,0.,graphite,ax)


def desk(c,m):
    ash,olive,bronze,graphite,steel,pad,rubber,ivory=m
    holes=((-111.4,30.6/3.7,8.35,43.16/3.7,7.3),(0.,97.8/3.7,11.52,40.53/3.7,7.6),
           (111.4,30.6/3.7,8.35,43.16/3.7,7.3))
    geom(c,PANEL,*skin((-255.2,-55.1,55.1,255.2),holes,18.7,FN,(-137.69/3.7,188.89/3.7),28),
         ash,lambda x,v,n:deskframe(x,v*3.7,n))
    p=((18.66,-136.9),(19.43,-142.29),(23.46,-143.01),(64.54,-143.01),(70.88,-142.65),
       (73.31,-140.15),(74.07,-133.02),(74.07,-121.42),(73.39,-119.81),(71.50,-119.4),
       (69.99,-120.52),(69.77,-122.03),(69.77,-130.18),(68.9,-131.84),(66.96,-132.0),
       (25.09,-132.0),(24.65,-130.42),(24.65,-121.69),(18.66,-121.69))
    geom(c,LEDGE,*blank(p,flat(-249.9),flat(249.9)),olive,lambda n,v,x:deskframe(x,v,n))
    rr(c,"Desk_Page_bottom_lip_vibration_damping",0.,-134.25,242.81,1.21,.72,66.87,69.77,pad,deskframe)
    rr(c,"Desk_Bronze_reveal_below_rounded_ash_panel",0.,-115.43,248.13,1.27,.93,25.31,26.03,bronze,deskframe)
    rr(c,"Desk_Moving_clevis_bracket_base_behind_ash",0.,6.15,32.1,40.43,10.42,13.6,19.05,olive,deskframe)
    q=((-.13,3.8),(1.16,13.2),(10.52,16.4),(17.05,16.4),(17.05,-23.44),(8.83,-22.9),(2.42,-14.92),(-3.25,-6.52))
    geom(c,"Desk_Pitched_inner_joint_coated_web",*blank(q,flat(-12.4),flat(12.4)),olive,lambda n,v,x:deskframe(x,v,n))
    disc(c,"Desk_Real_rotating_hinge_axis_ring",0.,0.,-12.96,12.96,9.45,4.71,bronze,lambda n,v,x:deskframe(x,v,n))
    for s,j in ((1,"Right"),(-1,"Left")):
        x=s*LX
        rr(c,"Desk_"+j+"_Fixed_page_latch_mount_in_front_of_lip",x,CV-3.42,8.41,5.45,2.42,69.42,74.7,olive,deskframe)
        disc(c,"Desk_"+j+"_Fixed_real_page_latch_pin",CN,CV,x-8.91,x+8.91,2.59,0.,steel,lambda n,v,a:deskframe(a,v,n))
        for k in (-1.,1.):
            disc(c,"Desk_"+j+"_Moving_spring_bushing_"+str(k),CN,CV,x+k*4.67-1.31,x+k*4.67+1.31,4.66,2.67,bronze,
                 lambda n,v,a:deskframe(a,v,n))
        for k in (-1,1):
            Q=[deskframe(x+k*4.67,v,n) for v,n in ((CV,CN),(CV+4.13,69.4),(CV+10.9,62.1),
                (CV+17.7,49.38),(CV+19.4,38.76),(CV+18.38,30.63),(CV+16.47,28.18))]
            pipe(c,"Desk_"+j+"_Moving_spring_page_retainer_wire_"+str(k),Q,1.42,bronze,True,(1.,0.,0.))
        rr(c,"Desk_"+j+"_Moving_retainer_soft_paper_pad",x,CV+16.5,6.72,2.09,1.62,26.44,30.63,rubber,deskframe)
    write(c,"Desk_Normal_reading_Ashline_name",CAPTION,25.32,25.68,graphite,deskframe)
    for x in (-230.,230.):
        for v in (-109.64,160.45):
            disc(c,"Desk_Small_recessed_panel_keeper_"+str(x)+str(v),x,v,25.29,25.72,2.37,0.,bronze,deskframe)

def pbr(n=1024):
    r=np.random.default_rng(731428);k=np.arange(n,dtype=np.float32)/n
    u=k[None,:];v=k[:,None];a=lattice(r,26,n);b=lattice(r,189,n)
    x=v+.047*np.sin(u*math.tau+.77)+.0074*np.sin(3.*u*math.tau)+.0015*a
    stripe=(.5+.5*np.sin(math.tau*(48.*x+.445*np.sin(5.*math.tau*x))))**4.5
    pore=(.5+.5*np.sin(math.tau*(161.*x+.42*np.sin(6.*math.tau*x))))**9
    val=(1.+.07*a+.061*stripe-.129*pore+.025*b)[...,None]*np.array((.627,.472,.332),dtype=np.float32)
    h=.07*stripe-.112*pore+.022*b
    dx=.16*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1));dy=.16*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    z=np.sqrt(1.+dx*dx+dy*dy)
    return val,np.stack((.5-.5*dx/z,.5+.5*dy/z,.5+.5/z),axis=-1)

def materials(out):
    ash,b=mat("H073 original roasted pale brown ash satin wood",.484,(.379,.245,.141))
    nt=ash.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h073ash_",dir=out) as d:
        for k,v in zip(("BaseColor","Normal"),pbr()):
            p=Path(d)/("H073_ash_"+k+".png");png(p,v)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H073 original ash "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            f=nt.nodes.new("ShaderNodeTexImage");f.image=im;maps.append(f)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    f=nt.nodes.new("ShaderNodeNormalMap");f.uv_map="UVMap";f.inputs["Strength"].default_value=.74
    nt.links.new(maps[1].outputs["Color"],f.inputs["Color"]);nt.links.new(f.outputs["Normal"],b.inputs["Normal"])
    olive=mat("H073 velvety deep pine olive powdered frame",.45,(.106,.167,.123),.61)[0]
    bronze=mat("H073 honey oxidized bronze wire and hardware",.356,(.497,.316,.155),.70)[0]
    graphite=mat("H073 smoked grey olive clamps and printed detail",.541,(.069,.081,.061),.21)[0]
    steel=mat("H073 warm sealed nickel telescoping post",.344,(.476,.422,.346),.79)[0]
    pad=mat("H073 dark moss leather felt isolators",.73,(.097,.104,.063),.03)[0]
    rubber=mat("H073 deep graphite warm grey non-slip rubber",.706,(.038,.043,.035),.02)[0]
    ivory=mat("H073 warm mineral trim",.671,(.69,.591,.438),.02)[0]
    return ash,olive,bronze,graphite,steel,pad,rubber,ivory

def product(c,m):
    base(collection("01 • Three ash legs, open post and actual tilt hinge",c),m)
    desk(collection("02 • Back for two pages plus active retainers",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H073 Ashline • two-page adjustable floor music stand",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original music stand with actual tilt and telescoping geometry. No structural certification."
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





def axes(angle):
    t=math.radians(angle);return (0.,math.sin(t),math.cos(t)),(0.,-math.cos(t),math.sin(t))
def local(q,a=PA,high=0.):
    u,v=axes(a);x,y,z=q;p=(x,y,z-PZ-high)
    return x,sum(x*y for x,y in zip(p,u)),sum(x*y for x,y in zip(p,v))
def hit(ray,n,p,d,L,k,target,epsilon):
    q=ray(n,p,d,L)
    if q is None:raise ValueError(n+" actual target surface missing")
    close(q[k],target,epsilon,n+" expected geometric witness")
def inspect_geometry(ray):
    V,N=axes(PA);minus=lambda v:tuple(-x for x in v)
    for x,v in ((-111.4,30.6),(0.,97.8),(111.4,30.6)):
        p=deskframe(x+.29,v+.43,71.)
        if ray(PANEL,p,minus(N),71.) is not None:raise ValueError("solid in a real board cutout")
        q=ray(PANEL,deskframe(x+13.21,v+.43,71.),minus(N),71.)
        if q is None:raise ValueError("board lost real material around aperture")
        close(local(q)[2],FN,.027,"actual music sheet face")
    for x in (-211.,-63.,63.,211.):
        q=ray(LEDGE,deskframe(x,-113.01,46.39),minus(V),29.5)
        if q is None:raise ValueError("missing real lower folded score ledge")
        close(local(q)[1],-132.,.027,"physical music ledge below pages")
        q=ray(LEDGE,deskframe(x,-125.3,86.),minus(N),28.4)
        if q is None:raise ValueError("missing paper retention lip")
        close(local(q)[2],74.07,.03,"real rolled lip")
    for s,j in ((1,"Right"),(-1,"Left")):
        q=ray("Desk_"+j+"_Moving_retainer_soft_paper_pad",deskframe(s*LX+.35,CV+16.68,22.46),N,10.3)
        if q is None:raise ValueError("missing real spring hold-down")
        close(local(q)[2],26.44,.027,"nearly flush with the face of actual staged A4 page")
    for a,n in FEET:
        at=legframe(a)
        hit(ray,n+"_Separate_elliptic_silicone_foot_shoe",at(349.71,.25,-6.18),(0.,0.,1.),13.5,2,0.,.026)
        P=at(37.14,-22.21,181.81);d=at(0.,1.,0.)
        hit(ray,n+"_Physical_leg_axle_crosses_hub",P,d,8.07,2,181.81,.047)
    if ray(BOTTOM,(.25,.18,TOP_TUBE+20.),(0.,0.,-1.),645.) is not None:raise ValueError("lower post not hollow")
    hit(ray,BOTTOM,(14.32,.13,TOP_TUBE+20.),(0.,0.,-1.),45.,2,TOP_TUBE,.023)
    hit(ray,INNER,(21.16,.11,701.28),(-1.,0.,0.),15.7,0,12.9595,.016)
    if ray("True_split_bronze_height_lock_collar",(29.85,.31,755.92),(-1.,0.,0.),13.2) is not None:
        raise ValueError("no physical split clearance left in collar")
    for s,j in ((1,"R"),(-1,"L")):
        if ray(j+"_True_open_clevis_side_bearing",(s*27.85,.42,PZ+.18),(-s,0.,0.),17.65) is not None:
            raise ValueError("main clevis has no actual axial opening")
    hit(ray,"Fixed_through_transverse_sound_desk_pivot_axle",(29.19,.18,PZ+.17),(-1.,0.,0.),8.6,0,24.54,.027)
    for word,x,v,d in CAPTION:
        for a,b,on in glyph(word,x,v,d):
            p=deskframe(a,b,33.3)
            if (ray("Desk_Normal_reading_Ashline_name",p,minus(N),13.) is not None)!=on:
                raise ValueError("name is not right-reading")
    return {"two_separate_supported_A4_pages":True,"real_ledge_depth_before_lip_mm":44.37,
            "physical_telescope_radial_gap_mm":.28,"independent_spring_page_holders":2,"three_real_coplanar_feet":3}
def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={PANEL:-4,BOTTOM:0,"Desk_Real_rotating_hinge_axis_ring":0,"L_True_open_clevis_side_bearing":0,"R_True_open_clevis_side_bearing":0}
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
    z=lambda n:[1000.*(obs[n].matrix_world@v.co).z for v in obs[n].data.vertices]
    h=max(z(BOTTOM))-min(z(INNER))
    close(h,291.5,.025,"actual supported telescoping overlap")
    if h-HIGH<130.:raise ValueError("raised photo pose not enough overlap")
    f.update(normal_overlap_mm=round(h,3),photography_raise_mm=HIGH,raised_overlap_mm=round(h-HIGH,3),
        normal_angle_from_vertical_deg=PA,alternate_angle_from_vertical_deg=FA)
    return {"format":label,"passed":True,"parts":rows,"geometric_support":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));z,k=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or k!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(f.read(z))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("images",[]))!=2:
            raise ValueError("asset exports lost UV parts or packed ash maps")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("individual mesh missing UV")
        if any("bufferView" not in im for im in q["images"]):raise ValueError("ash maps not embedded")
    print("H073 QA "+json.dumps(d),flush=True)


def papers(c):
    paper=mat("Photo only wheat ivory original sheet paper",.751,(.735,.650,.493))[0]
    ink=mat("Photo only original muted slate score ink",.674,(.068,.074,.061))[0]
    for k,x in enumerate((-113.,113.)):
        title="PINE STUDY" if k==0 else "ASH STUDY"
        p=[(x-105.,FZ),(x+105.,FZ),(x+105.,FZ+297.),(x-105.,FZ+297.)]
        geom(c,"Photo only actual A4 illustrated blank and original score "+str(k+1),*blank(p,flat(25.61),flat(26.44)),paper,deskframe)
        write(c,"Photo only original printed page title "+str(k),((title,x-49.1,145.97,1.62),),
              26.411,26.52,ink,deskframe)
        lines=[]
        def bar(u0,u1,v0,v1):return [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
        beats=(6,4,8,7,2,4,5,3,7,6,3,5,4,8)
        for j in range(5):
            z=106.08-j*47.3
            for g in range(5):lines.append(bar(x-83.8,x+83.8,z-g*4.2-.354,z-g*4.2+.354))
            for i in range(5):
                u=x-83.8+i*41.9;lines.append(bar(u-.34,u+.34,z-16.8,z))
            for i in range(14):
                u=x-78.7+i*11.86;q=z-18.9+beats[(j+2*k+i)%14]*2.1
                lines.append([(u+2.43*math.cos(a*math.tau/14),q+1.72*math.sin(a*math.tau/14)) for a in range(14)])
                if i not in (6,11):lines.append(bar(u+2.08,u+2.64,q+.48,q+15.38))
                if i in (3,7,12):lines.append(bar(u+2.19,u+9.68,q+14.83,q+15.51))
        combine(c,"Photo only brand-new notation and clean staff geometry "+str(k),lines,26.419,26.535,ink,deskframe)

def pose(sc,c,view):
    if view in ("raised","side"):
        high=HIGH if view=="raised" else 0.;p=Matrix.Translation(Vector((0.,0.,PZ/1000.)))
        M=Matrix.Translation(Vector((0.,0.,high/1000.)))
        R=p@Matrix.Rotation(math.radians(PA-FA),4,"X")@p.inverted()
        above=(INNER,"Riser_housing_at_fixed_clevis_plinth","Fixed_clevis_base","L_True_open_clevis_side_bearing",
           "R_True_open_clevis_side_bearing","L_Outer_brass_axis_anti_shake_shoulder","R_Outer_brass_axis_anti_shake_shoulder",
           "Fixed_through_transverse_sound_desk_pivot_axle","Right_angled_thumb_wheel_for_the_desk_pitch",
           "Rubber_wheel_press_disk_textured_rim")
        for o in sc.objects:
            if o.name.startswith("Desk_"):o.matrix_world=M@R@o.matrix_world
            elif o.name in above:o.matrix_world=M@o.matrix_world
    if view in ("loaded","stage","pageflip"):
        papers(c)
        bpy.context.view_layer.update()
        _,N=axes(PA)
        pp=deskframe(-LX,CV+16.55,22.)
        A=cast(sc.objects["Photo only actual A4 illustrated blank and original score 1"],pp,N,12.)
        B=cast(sc.objects["Desk_Left_Moving_retainer_soft_paper_pad"],pp,N,12.)
        if A is None or B is None:raise ValueError("photo retainer not aligned with A4 score")
        _,V=axes(PA);Q=deskframe(-LX,CV+16.55,30.9)
        front=cast(sc.objects["Photo only actual A4 illustrated blank and original score 1"],Q,tuple(-i for i in V),10.)
        if front is None:raise ValueError("photo sheet face is absent")
        close(local(front)[2],local(B)[2],.018,"paper meets actual physical page latch pad")
    if view=="pageflip":
        p=Matrix.Translation(Vector(tuple(x/1000. for x in deskframe(LX,CV,CN))))
        M=p@Matrix.Rotation(math.radians(25.),4,"X")@p.inverted()
        for o in sc.objects:
            if o.name.startswith("Desk_Right_Moving_"):o.matrix_world=M@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    c=collection("Photo only • quiet home music practice station",sc.collection);pose(sc,c,a.view)
    floor=mat("Photo only muted juniper-gray floor",.824,(.115,.145,.133))[0]
    coat_rect(c,"Photo only single floor catches three tripod shadows",-4500.,4500.,-4400.,4700.,-25.,-.13,floor,r=26.,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.27 if a.view in ("hero","loaded","raised","side") else .84))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.17
    sc.world=bpy.data.worlds.new("Photo only quiet warm home-wall ambient");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.517,.522,.475,1.)
    bg.inputs["Strength"].default_value=.31
    for n,p,w,ws,hs,col,look in (
        ("Warm natural broad off-left loft window",(-1.52,-1.62,2.06),816.,1.39,1.33,(1.,.848,.724),(0.,-.04,.693)),
        ("Cool long aperture for dark olive shaft and pages",(1.25,-.71,1.46),388.,.51,1.28,(.801,.910,1.),(.035,.02,.731)),
        ("Warm side separation on plywood and tripod",( -.47,1.13,1.98),391.,.83,.71,(1.,.872,.735),(.0,.03,.789)),
        ("Quiet room shadow fill",(.42,-1.32,1.91),264.,1.4,1.38,(.956,.942,.875),(0.,.002,.61))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((1.08,-2.68,1.50),(0.,.002,.64),1.25),
           "loaded":((.69,-2.46,1.51),(0.,-.009,.635),1.23),
           "raised":((.88,-2.53,1.54),(0.,.002,.715),1.31),
           "side":((2.48,-.97,1.52),(0.,0.,.65),1.22),
           "stage":((.322,-1.61,1.48),(0.,-.016,1.061),.628),
           "feet":((.72,-1.39,.84),(0.,-.025,.118),.927),
           "clamp":((.34,-.69,1.27),(0.,.005,.906),.441),
           "pageflip":((.73,-1.12,1.4),(.118,-.059,.991),.408)}
    p,t,z=modes[a.view];bpy.ops.object.camera_add(location=p)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.004
    aim(cam,t);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
