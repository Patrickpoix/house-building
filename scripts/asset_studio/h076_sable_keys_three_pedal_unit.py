"""H076 • Sable Keys original floor triple pedal unit for digital keyboard.
Functional references only: Korg PU-2 and Roland RPU-3 separate floor units.
https://www.korg.com/us/products/accessories/pu_2/
https://www.roland.com/US/products/rpu-3/
Independently pivoting soft, sostenuto and damper pedals, three visible return
springs and true shutter openings. Original nonfunctional appearance asset.
No pinout, electronics, realtime spring force or connector certification.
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
ID="H076"
REFS=("https://www.korg.com/us/products/accessories/pu_2/","https://www.roland.com/US/products/rpu-3/")
PEDALS=((-93.5,"Soft",6.3),(0.0,"Sostenuto",6.9),(93.5,"Damper",7.3))
YP=33.4;ZP=34.8;SY=55.25;ZS=41.85;ZT=55.25
TOP="Floating_satin_walnut_top_conceals_real_pedal_springs"
FRONT="Front_shell_with_three_real_independent_pedal_wells"
REAR="Rear_bulkhead_with_true_keyed_accessory_port_opening"
FACE="Right_reading_three_actual_pedal_names_on_walnut"
FLOOR=7.41
EXPECTED=104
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
LABELS=(("SOFT",-112.5,-9.55,1.56),("SOSTENUTO",-38.1,-9.55,1.48),("DAMPER",65.42,-9.55,1.55))
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","half","full","three","mechanism","rear","side","footprint"),default="hero")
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
def base(c,m):
    wood,deep,brass,ink,pad,steel,cream,olive,red=m
    rr(c,"True_broad_mat_steel_weighted_floor_pan",0.,-11.18,156.17,114.71,16.74,3.91,FLOOR,deep)
    rr(c,"Front_recessed_heel_traction_insert",0.,-114.52,145.27,8.47,5.25,6.42,7.64,pad)
    for i,(x,y) in enumerate(((-119.9,-93.9),(119.9,-93.9),(-119.9,72.5),(119.9,72.5))):
        disc(c,"Contact_rubber_four_independent_feet_"+str(i),x,y,.0,4.13,11.25,0.,ink,fn=None)
        disc(c,"Molded_pad_reinforcement_under_floor_"+str(i),x,y,3.3,4.53,11.71,6.35,brass,fn=None)
    rr(c,TOP,0.,28.93,155.32,65.18,12.56,56.12,61.16,wood)
    rr(c,"Under_desk_rear_holder_stop_for_spring_caps",0.,57.52,131.74,12.18,4.36,55.26,56.3,deep)
    rr(c,"Slimmed_antique_copper_line_under_walnut_case",0.,28.72,154.93,64.49,11.64,55.06,56.28,brass)
    for s,n in ((-1.,"L"),(1.,"R")):
        rr(c,n+"_Curved_olive_taper_case_side",29.14,32.93,64.84,25.65,11.27,148.31,156.27,olive,
           lambda y,z,x:(s*x,y,z))
        rr(c,n+"_Small_scalloped_side_rise_and_chamfer",32.4,48.32,51.38,1.2,.94,155.74,156.67,brass,
           lambda y,z,x:(s*x,y,z))
    doors=tuple((x,32.56,19.14,14.28,5.53) for x,n,d in PEDALS)
    geom(c,FRONT,*skin((-153.42,-47.6,47.6,153.42),doors,-36.7,-32.65,(7.13,56.52),25),olive,xz)
    geom(c,REAR,*skin((-154.19,154.19),[(0.,34.37,10.68,7.62,3.69)],91.45,95.74,(7.29,56.51),32),olive,xz)
    for s,n in ((-1,"L"),(1,"R")):
        rr(c,n+"_Back_traction_floor_curl",s*107.37,-97.24,17.77,12.11,7.17,7.31,7.83,ink)
    rr(c,"Central_front_housing_logo_copper_line",0.,49.4,24.2,.68,.51,-37.01,-36.62,brass,xz)
    write(c,FACE,LABELS,61.08,61.40,cream,fn=None)

def link(c,x,n,m):
    wood,deep,brass,ink,pad,steel,cream,olive,red=m
    rr(c,n+"_Independent_floor_socket_prism",x,YP,23.36,11.89,4.87,7.10,13.01,deep)
    for s,name in ((-1,"left"),(1,"right")):
        X=x+s*18.66
        rr(c,n+"_Fixed_"+name+"_axle_side_support",YP,22.63,9.65,13.62,3.33,X-2.81,X+2.81,olive,axial)
        disc(c,n+"_Fixed_"+name+"_open_pedal_bearing",YP,ZP,X-3.15,X+3.15,6.66,3.66,brass,axial)
    disc(c,n+"_Actual_separate_pedal_pivot_pin",YP,ZP,x-23.73,x+23.73,3.598,0.,steel,axial)
    disc(c,n+"_Moving_pedal_sleeve_same_true_axis",YP,ZP,x-14.11,x+14.11,6.43,3.657,deep,axial)
    rr(c,n+"_Fixed_lower_toe_travel_stop",x,-91.72,13.27,5.19,3.91,FLOOR-.04,8.37,pad)
    disc(c,n+"_Spring_top_copper_socket",x,SY,54.89,56.34,7.12,2.61,brass,fn=None)
    disc(c,n+"_Moving_lower_open_spring_guide",x,SY,40.14,42.16,6.37,2.53,brass,fn=None)
    disc(c,n+"_Moving_spring_plunger_attach_to_lever",x,SY,38.39,43.18,2.44,0.,steel,fn=None)
    q=[]
    for i in range(133):
        t=i/132;a=math.tau*6.*t+.22
        q.append((x+5.18*math.cos(a),SY+5.18*math.sin(a),ZS+.58+(ZT-ZS-1.16)*t))
    pipe(c,n+"_Actual_independent_closed_coiled_return_spring",q,.58,steel,False,(0.,0.,1.))


SECTIONS=((-109.23,28.39,9.07,2.37),(-106.12,29.06,17.31,2.91),(-101.42,30.05,20.83,3.46),
          (-94.34,31.2,23.16,3.77),(-82.61,32.14,25.18,3.98),(-73.45,32.94,24.91,4.35),
          (-57.08,33.25,21.21,4.35),(-47.63,33.87,18.21,4.19),(-34.41,34.84,14.17,4.12),
          (-16.41,34.74,11.54,4.38),(1.2,34.61,11.52,4.39),(22.38,34.72,11.54,4.76),
          (YP,34.8,11.54,4.87),(48.48,35.78,10.89,4.73),(57.58,36.61,10.52,4.53),(62.52,36.88,7.65,2.72))
def contact_z(y):
    for (a,u,_,d),(b,v,_,e) in zip(SECTIONS,SECTIONS[1:]):
        if a<=y<=b:
            L=(y-a)/(b-a);return (u+d)*(1.-L)+(v+e)*L
    raise ValueError(y)
def pedal(c,x,n,m):
    wood,deep,brass,ink,pad,steel,cream,olive,red=m
    pts=[];f=[];u=[];N=len(rounded(-1.,1.,-1.,1.,.48))
    for y,z,w,h in SECTIONS:
        pts.extend((a,y,b) for a,b in rounded(x-w,x+w,z-h,z+h,min(3.12,h*.81)))
    for k,(s,t) in enumerate(zip(SECTIONS,SECTIONS[1:])):
        for i in range(N):
            j=(i+1)%N;a=k*N;b=a+N
            f.append((a+i,a+j,b+j,b+i));u.append(((i/N,k/len(SECTIONS)),((i+1)/N,k/len(SECTIONS)),
             ((i+1)/N,(k+1)/len(SECTIONS)),(i/N,(k+1)/len(SECTIONS))))
    for k in (0,len(SECTIONS)-1):
        a=k*N;q=tuple(range(a,a+N));q=q[::-1] if k==0 else q
        f.append(q);u.append(tuple((.5+(pts[i][0]-x)/54.,.5+(pts[i][2]-35.)/16.) for i in q))
    geom(c,n+"_Moving_shaped_brass_pedal_lever",pts,f,u,brass)
    a=((-104.86,11.58),(-101.12,17.8),(-94.75,21.48),(-85.71,23.03),(-75.83,23.24),(-68.77,22.43),
        (-61.78,19.85),(-55.60,16.12))
    S=sorted(set([y for y,w in a]+[y for y,*_ in SECTIONS if a[0][0]<y<a[-1][0]]));v=[];F=[];U=[]
    for y in S:
        w=next(l+(r-l)*(y-p)/(q-p) for (p,l),(q,r) in zip(a,a[1:]) if p<=y<=q)
        z=contact_z(y)
        v.extend(((x-w,y,z-.16),(x+w,y,z-.16),(x+w,y,z+.90),(x-w,y,z+.90)))
    def triangle(q,side=False):
        F.append(tuple(q))
        if side:U.append(((0.,0.),(.82,0.),(.82,.07),(0.,.07)))
        else:U.append(tuple(((v[i][0]-x)/50.+.5,(v[i][1]+106.)/52.) for i in q))
    for j in range(len(S)-1):
        a=j*4;b=a+4
        for i in range(4):
            q=(i+1)%4;triangle((a+i,a+q,b+q,b+i),i%2==1)
    triangle((0,1,2,3),True);i=4*(len(S)-1);triangle((i+3,i+2,i+1,i),True)
    geom(c,n+"_Moving_separate_warm_polished_foot_contact_surface",v,F,U,brass)
    for i in range(9):
        y=-99.42+4.29*i
        half=(15.4 if i==0 else 18.16 if i>=7 else 19.23)
        q=rounded(x-half,x+half,y-.845,y+.845,.654)
        geom(c,n+"_Moving_damped_foot_tread_"+str(i),*blank(q,lambda _,b:contact_z(b)+.84,
             lambda _,b:contact_z(b)+1.31),pad)

def port(c,m):
    wood,deep,brass,ink,pad,steel,cream,olive,red=m
    geom(c,"Actual_rear_five_pin_keyed_open_socket_aperture",*skin((-10.41,10.41),[(0.,34.37,7.98,5.36,2.53)],
         90.77,96.25,(26.96,42.91),24),steel,xz)
    rr(c,"Inert_real_socket_floor_at_depth",0.,34.37,7.93,5.29,2.44,87.55,88.67,ink,xz)
    for i,(x,z) in enumerate(((-4.19,34.17),(-2.1,36.86),(0.,34.17),(2.1,36.86),(4.19,34.17))):
        disc(c,"Physical_connector_contact_"+str(i+1),x,z,88.31,95.28,.57,0.,brass)
    rr(c,"Rear_top_key_rail_of_recessed_connector",0.,38.45,3.67,.793,.62,89.8,95.65,deep,xz)
    for x,n in ((-16.88,"L"),(16.88,"R")):
        disc(c,n+"_Rear_captured_socket_flange_screw",x,34.37,95.65,96.23,2.54,0.,brass)
        rr(c,n+"_Dark_hardware_driver_slot",x,34.37,1.62,.271,.201,96.18,96.38,ink,xz)

def pbr(n=1024):
    rng=np.random.default_rng(761432);k=np.arange(n,dtype=np.float32)/n
    u=k[None,:];v=k[:,None];a=lattice(rng,33,n);b=lattice(rng,172,n)
    z=v+.039*np.sin(u*math.tau+.44)+.016*np.sin(3*u*math.tau+.51)+.0027*a
    S=(.5+.5*np.sin(math.tau*(47.1*z+.559*np.sin(5.1*math.tau*z))))**4
    P=(.5+.5*np.sin(math.tau*(140.4*z+.38*np.sin(4.9*math.tau*z))))**8
    col=(1.+.07*a+.048*S-.14*P+.032*b)[...,None]*np.array((.51,.338,.222),dtype=np.float32)
    h=.073*S-.116*P+.027*b
    dx=.23*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1));dy=.23*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    R=np.sqrt(1.+dx*dx+dy*dy)
    return col,np.stack((.5-.5*dx/R,.5+.5*dy/R,.5+.5/R),axis=-1)

def materials(out):
    wood,b=mat("H076 genuine original baked smoked honey walnut lid",.47,(.38,.215,.118))
    nt=wood.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h076walnut_",dir=out) as t:
        for k,v in zip(("BaseColor","Normal"),pbr()):
            p=Path(t)/("H076_walnut_"+k+".png");png(p,v)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H076 original walnut "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            f=nt.nodes.new("ShaderNodeTexImage");f.image=im;maps.append(f)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    nm=nt.nodes.new("ShaderNodeNormalMap");nm.uv_map="UVMap";nm.inputs["Strength"].default_value=.62
    nt.links.new(maps[1].outputs["Color"],nm.inputs["Color"]);nt.links.new(nm.outputs["Normal"],b.inputs["Normal"])
    deep=mat("H076 quiet charcoal warm olive steel floor pan",.444,(.112,.139,.107),.64)[0]
    brass=mat("H076 brushed honey bronze pedal and soft fixtures",.352,(.513,.274,.133),.79)[0]
    ink=mat("H076 graphite moss low bounce floor pads",.674,(.038,.054,.046),.06)[0]
    pad=mat("H076 dark espresso dark felt under mechanism",.738,(.079,.061,.052),.018)[0]
    steel=mat("H076 warm gray nickel axle and spring metal",.34,(.475,.426,.358),.81)[0]
    cream=mat("H076 natural parchment case legends",.531,(.79,.657,.446),.12)[0]
    olive=mat("H076 muted gray-green powder coated pedal housing",.497,(.152,.208,.153),.55)[0]
    red=mat("H076 quiet discarded rust plating accent",.51,(.28,.121,.082),.36)[0]
    return wood,deep,brass,ink,pad,steel,cream,olive,red

def product(c,m):
    b=collection("01 • Warm casing, footrest and rear output",c);base(b,m);port(b,m)
    for x,n,deg in PEDALS:
        d=collection("02 • "+n+" individual pedal, axle and return spring",c);link(d,x,n,m);pedal(d,x,n,m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H076 Sable Keys • original standalone triple keyboard pedal unit",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original standalone keyboard pedal geometry with three real pivots. No electronics or operational guarantee."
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





def hit(ray,n,p,d,L,k,target,epsilon):
    q=ray(n,p,d,L)
    if q is None:raise ValueError(n+" actual target surface missed")
    close(q[k],target,epsilon,n+" physical witness")
def press_xyz(x,y,z,a):
    t=math.radians(a);C=math.cos(t);S=math.sin(t)
    return x,YP+(y-YP)*C-(z-ZP)*S,ZP+(y-YP)*S+(z-ZP)*C
def inspect_geometry(ray):
    down=(0.,0.,-1.);out=(0.,1.,0.);back=(0.,-1.,0.)
    for x,n,d in PEDALS:
        p=(x+.19,-42.61,32.55)
        if ray(FRONT,p,out,17.1) is not None:raise ValueError("false independent pedal passage")
        hit(ray,FRONT,(x+20.94,-42.61,32.55),out,17.1,1,-36.7,.027)
        hit(ray,n+"_Actual_separate_pedal_pivot_pin",(x+27.79,YP+.14,ZP+.18),(-1.,0.,0.),11.34,0,x+23.73,.023)
        if ray(n+"_Moving_pedal_sleeve_same_true_axis",(x+21.56,YP+.14,ZP+.18),(-1.,0.,0.),45.) is not None:
            raise ValueError("true sleeve pivot bore is plugged")
        hit(ray,n+"_Fixed_lower_toe_travel_stop",(x+.26,-91.65,15.24),down,12.7,2,8.37,.026)
        hit(ray,n+"_Spring_top_copper_socket",(x+4.5,SY+.2,59.4),down,12.1,2,56.34,.019)
        hit(ray,n+"_Moving_separate_warm_polished_foot_contact_surface",(x+.21,-83.16,43.54),down,19.8,
            2,contact_z(-83.16)+.9,.037)
    for i,(x,y) in enumerate(((-119.9,-93.9),(119.9,-93.9),(-119.9,72.5),(119.9,72.5))):
        hit(ray,"Contact_rubber_four_independent_feet_"+str(i),(x+.26,y+.12,-4.79),(0.,0.,1.),9.7,2,0.,.018)
    if ray(REAR,(.27,103.9,34.51),back,13.8) is not None:raise ValueError("rear connector case opening shut")
    if ray("Actual_rear_five_pin_keyed_open_socket_aperture",(1.13,104.11,34.72),back,14.4) is not None:
        raise ValueError("bare rear socket has blocked cavity")
    hit(ray,"Physical_connector_contact_3",(.14,103.7,34.25),back,15.1,1,95.28,.024)
    for word,x,y,d in LABELS:
        for u,v,on in glyph(word,x,y,d):
            if (ray(FACE,(u,v,68.99),down,14.) is not None)!=on:raise ValueError("a physical pedal role label is reversed")
    return {"three_independent_bored_pedal_pivots":3,"three_independent_return_springs":3,"four_true_floor_contact_feet":4,
            "rear_appearance_only_five_pin_interface":True,"right_reading_separate_pedal_labels":True}

def motion(coords):
    vals={}
    for x,n,a in PEDALS:
        p=coords(n+"_Moving_shaped_brass_pedal_lever")
        mar=[];yoke=[]
        for mode in range(21):
            ang=a*mode/20.
            for X,Y,Z in p:
                U,V,W=press_xyz(X,Y,Z,ang)
                mar.append(W-(7.64 if V<=-106.05 else 8.37 if abs(V+91.72)<5.19 and abs(U-x)<13.27 else FLOOR))
                if -37.13<V<-32.25:
                    yoke.append(min(18.2-abs(U-x),W-18.28,46.84-W))
        tip=(x,-108.5,28.36);q=press_xyz(*tip,a)
        delta=press_xyz(x,SY,ZS,a)[2]-ZS
        if not yoke or min(mar)<.23 or min(yoke)<.39 or not 1.6<delta<3.1:
            raise ValueError(f"{n}: insufficient motion floor/case margin or compressed spring bound: {min(mar)} {min(yoke,default=-1)} {delta}")
        vals[n]={"angle_degrees":a,"live_toe_drop_mm":round(tip[2]-q[2],4),
                 "min_floor_margin_mm":round(min(mar),4),"min_case_well_margin_mm":round(min(yoke),4),
                 "actual_spring_lower_seat_rise_mm":round(delta,4)}
    return vals

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={FRONT:-4,REAR:0,"Actual_rear_five_pin_keyed_open_socket_aperture":0,"Damper_Moving_pedal_sleeve_same_true_axis":0}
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
    data=inspect_geometry(lambda n,p,d,L:cast(obs[n],p,d,L))
    def xyz(n):
        o=obs[n];return [tuple(1000.*x for x in o.matrix_world@v.co) for v in o.data.vertices]
    data["independent_geometric_motion"]=motion(xyz)
    return {"format":label,"passed":True,"parts":rows,"pedal_mechanical_geometry":data}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));z,k=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or k!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(f.read(z))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("images",[]))!=2:
            raise ValueError("missing editable mesh or baked walnut maps")
        if any("TEXCOORD_0" not in t["attributes"] for m in q["meshes"] for t in m["primitives"]):raise ValueError("individual UV")
        if any("bufferView" not in i for i in q["images"]):raise ValueError("embedded walnut maps missing")
    print("H076 QA "+json.dumps(d),flush=True)


def pose(sc,v):
    ds={}
    if v=="half":ds["Damper"]=3.65
    if v=="full":ds["Damper"]=7.3
    if v=="three":ds={"Soft":4.91,"Sostenuto":5.6,"Damper":7.3}
    for x,n,a in PEDALS:
        a=ds.get(n,0.)
        if a==0.:continue
        T=Matrix.Translation(Vector((0.,YP/1000.,ZP/1000.)))
        R=T@Matrix.Rotation(math.radians(a),4,"X")@T.inverted()
        for o in sc.objects:
            if o.name.startswith(n+"_Moving_"):o.matrix_world=R@o.matrix_world
        coil=sc.objects[n+"_Actual_independent_closed_coiled_return_spring"]
        _,Y,Z=press_xyz(x,SY,ZS,a)
        inv=coil.matrix_world.inverted()
        for p in coil.data.vertices:
            xx,yy,zz=coil.matrix_world@p.co
            k=(ZT-1000.*zz)/(ZT-ZS);k=max(0.,min(1.,k))
            p.co=inv@Vector((xx,yy+k*(Y-SY)/1000.,zz+k*(Z-ZS)/1000.))
        coil.data.update()
    if v=="mechanism":
        names={TOP,"Slimmed_antique_copper_line_under_walnut_case",FACE,"Under_desk_rear_holder_stop_for_spring_caps"}
        M=Matrix.Translation(Vector((-.018,.035,.054)))
        for o in sc.objects:
            if o.name in names:o.matrix_world=M@o.matrix_world
    if v=="footprint":
        P=[o for o in sc.objects if o.type=="MESH"]
        m=Matrix.Rotation(math.pi,4,"X")
        z=min((m@o.matrix_world@v.co).z for o in P for v in o.data.vertices)
        m=Matrix.Translation(Vector((0.,0.,.00017-z)))@m
        for o in P:o.matrix_world=m@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • warm keyboard corner floor",sc.collection)
    floor=mat("Photo only quiet desaturated gray pine colored floor",.842,(.143,.158,.142))[0]
    coat_rect(c,"Photo only seamless gently raked floor",-1220.,1220.,-1011.,1030.,-24.,-.14,floor,r=18.6,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.88 if a.view in ("hero","mechanism","footprint") else .66))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.16
    sc.world=bpy.data.worlds.new("Photo only carefully muted warm keyboard room ambience");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.508,.518,.474,1.);bg.inputs["Strength"].default_value=.285
    s=-1. if a.view=="rear" else 1.
    for n,p,w,ws,hs,col,t in (
        ("Warm broad window lays a soft stripe across keys",(-.278,-s*.322,.271),30.2,.255,.163,(1.,.851,.713),(0.,-.03,.028)),
        ("Cool slim side wash keeps pedal travel readable",( .293,-s*.102,.128),14.9,.085,.190,(.807,.921,1.),(.054,-.055,.036)),
        ("Rear shoulder shadow on brass and walnut",(-.116,s*.213,.199),18.4,.162,.086,(1.,.869,.756),(.0,.059,.044)),
        ("Slight neutral fill under keyboard cabinet",(.071,-s*.126,.298),12.1,.191,.161,(.921,.936,.89),(.0,-.014,.023))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,t)
    mode={
      "hero":((.251,-.394,.226),(0.,-.016,.025),.421),
      "half":((.181,-.352,.121),(0.,-.045,.031),.371),
      "full":((.181,-.352,.121),(0.,-.045,.031),.371),
      "three":((.095,-.345,.152),(0.,-.046,.026),.367),
      "side":((.347,-.129,.115),(.023,-.02,.023),.369),
      "mechanism":((.231,-.269,.238),(.0,.021,.052),.385),
      "rear":((.147,.348,.13),(0.,.084,.035),.354),
      "footprint":((.124,.056,.332),(0.,.015,.032),.355)}
    p,t,z=mode[a.view];bpy.ops.object.camera_add(location=p)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.0008
    aim(cam,t);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
