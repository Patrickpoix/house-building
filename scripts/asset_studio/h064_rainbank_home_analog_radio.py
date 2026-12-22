"""H064 • Rainbank original warm domestic analog-style FM/AM table radio.
Functional references, not replicas, a circuit, or a reception specification:
https://www.sangean.com/product/wr-11-walnut
https://www.panasonic.com/ca/consumer/audio-video/audio/portable-audio/rf-2400.html
True graduated, right-reading face, independent moving pointer, centered speaker
behind a genuinely pierced grille, and actual nested telescoping antenna sections.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle
from h038_loam_room_thermostat import skin

ID="H064"
REFS=("https://www.sangean.com/product/wr-11-walnut",
      "https://www.panasonic.com/ca/consumer/audio-video/audio/portable-audio/rf-2400.html")
SHELL="Wrapped_satin_walnut_exterior_case_with_real_open_housing_core"
GRILLE="Actual_front_brass_11_open_loudspeaker_vent_slots"
DIAL="Actual_open_upper_FM_dial_rebate"
GLASS="Clear_independent_analog_scale_cover"
PTR="Actual_independent_analog_tuning_pointer"
NUMS="Normal_reading_frequency_glyphs_and_FM_designation"
REAR="Rear_cocoa_vent_panel_with_eight_open_tapered_slots"
EXPECTED=41
RAD_X=58.1
RAD_Z=56.1
Z=85.
ANCHOR=(101.3,-41.67,104.81)
GX=tuple(7.2+i*9.48 for i in range(12))
GS=tuple(((a+b)*.5,56.85,1.76,min(35.33,math.sqrt(max(230.,40.3**2-(((a+b)*.5)-57.1)**2))*.87),1.18)
         for a,b in zip(GX,GX[1:]))
RX=tuple(-103.9+i*16.32 for i in range(9))
RS=tuple(((a+b)*.5,82.7,3.19,9.72,2.57) for a,b in zip(RX,RX[1:]))
READINGS=(("88",29.0),("92",42.5),("96",56.0),("100",69.5),("104",83.0),("108",96.5))
GLYPH={
"0":"01110/10001/10011/10101/11001/10001/01110",
"1":"00100/01100/00100/00100/00100/00100/01110",
"2":"01110/10001/00001/00010/00100/01000/11111",
"3":"11110/00001/00001/01110/00001/00001/11110",
"4":"00010/00110/01010/10010/11111/00010/00010",
"5":"11111/10000/10000/11110/00001/00001/11110",
"6":"01110/10000/10000/11110/10001/10001/01110",
"7":"11111/00001/00010/00100/01000/01000/01000",
"8":"01110/10001/10001/01110/10001/10001/01110",
"9":"01110/10001/10001/01111/00001/00001/01110",
"A":"01110/10001/10001/11111/10001/10001/10001",
"M":"10001/11011/10101/10101/10001/10001/10001",
"F":"11111/10000/10000/11110/10000/10000/10000"}

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","dial","speaker","rear","antenna","tune"),default="hero")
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
def read(x,z,d):return -x,d,z

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*p) for p in v],f,uv,m,c,(0.,0.))

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return geom(c,n,*blank(rounded(x-w,x+w,y-h,y+h,r),flat(a),flat(b)),m,frame)

def batch(c,n,patch,a,b,m,frame=read):
    v=[];f=[];uv=[]
    for path in patch:
        w,g,u=blank(path,flat(a),flat(b));k=len(v)
        v.extend(w);f.extend(tuple(k+j for j in q) for q in g);uv.extend(u)
    return geom(c,n,v,f,uv,m,frame)

def rings(c,n,rows,m,frame=None):
    v=[];f=[];uv=[]
    for w,h,r,z,depth in rows:
        v.extend((x,t+z,depth) for x,t in rounded(-w,w,-h,h,r))
    k=len(v)//len(rows)
    for j in range(len(rows)):
        a=j*k;b=(j+1)%len(rows)*k
        for i in range(k):
            q=(i+1)%k
            f.append((a+i,a+q,b+q,b+i));uv.append(((i/k,j*.126),((i+1)/k,j*.126),
                                               ((i+1)/k,(j+1)*.126),(i/k,(j+1)*.126)))
    o=geom(c,n,v,f,uv,m,frame)
    for p in o.data.polygons:p.use_smooth=True
    return o

def spool(c,n,pr,xy,m,frame=xz,loop=False,seg=96,knurl=None):
    if knurl is None:knurl={}
    v=[];f=[];u=[]
    for j,(r,z) in enumerate(pr):
        for i in range(seg):
            a=i*math.tau/seg;r0=r+knurl.get(j,0.)*(.57+.43*math.cos(16.*a))
            v.append((xy[0]+r0*math.cos(a),xy[1]+r0*math.sin(a),z))
    for j in range(len(pr) if loop else len(pr)-1):
        a=j*seg;b=(j+1)%len(pr)*seg
        for i in range(seg):
            q=(i+1)%seg
            f.append((a+i,a+q,b+q,b+i))
            u.append(((i/seg,j/len(pr)),((i+1)/seg,j/len(pr)),((i+1)/seg,(j+1)/len(pr)),(i/seg,(j+1)/len(pr))))
    k=len(f)
    if not loop:
        for q in (tuple(range(seg-1,-1,-1)),tuple(range((len(pr)-1)*seg,len(pr)*seg))):
            f.append(q);u.append([(.5+(v[i][0]-xy[0])/112.,.5+(v[i][1]-xy[1])/112.) for i in q])
    o=geom(c,n,v,f,u,m,frame)
    for p in o.data.polygons:p.use_smooth=p.index<k
    return o

def glyph_tests(word,u,v,d):
    for j,a in enumerate(word):
        for r,p in enumerate(GLYPH[a].split("/")):
            for k,b in enumerate(p):
                yield u+(6*j+k)*d,v-r*d,b=="1"

def glyph_shapes(spec):
    q=[]
    for text,x,z,p in spec:
        for u,v,on in glyph_tests(text,x,z,p):
            if not on:continue
            h=.407*p
            q.append(((u-h,v-h),(u+h,v-h),(u+h,v+h),(u-h,v+h)))
    return q

def marks():
    spec=[(s,x-(len(s)*6-1)*.45*.5,91.57,.45) for s,x in READINGS]
    return spec+[("FM",23.7,80.85,.39)]

def casing(c,m):
    wood,face,dark,tin,pale,glass,grip,needle=m
    rings(c,SHELL,((113.4,52.86,17.8,57.21,-46.25),(115.5,53.94,18.36,57.21,-44.6),
        (117.29,55.38,18.73,57.40,-40.07),(117.65,55.51,18.53,57.41,36.88),
        (117.17,55.02,18.02,57.46,42.71),(115.44,54.38,17.89,57.46,46.12),
        (112.87,52.92,17.08,57.45,47.89),(109.8,50.19,14.48,57.47,48.76),
        (107.26,47.37,12.87,57.41,47.9),(106.44,46.94,12.31,57.4,43.9),
        (106.35,46.96,12.49,57.41,-42.63),(108.19,48.41,13.29,57.43,-46.26)),wood,xz)
    for x,y,n in ((-89.,-32.,"A"),(-89.,30.,"B"),(89.,-32.,"C"),(89.,30.,"D")):
        rr(c,n+"_independent_silicone_cabinet_foot",x,y,12.71,8.92,4.66,0.,3.8,grip)
    gl=tuple((x,z/8.,w,h/8.,.14) for x,z,w,h,r in GS)
    geom(c,GRILLE,*skin(GX,gl,48.12,52.12,(10./8.,104./8.),steps=20),tin,
         lambda u,z,d:(u,d,z*8.))
    p=((39.8,38.3),(40.82,40.73),(40.7,44.78),(39.54,45.73),(34.09,45.73),
       (33.73,43.66),(34.81,42.18),(39.07,41.6))
    spool(c,"Real_open_loudspeaker_surround_frame",p,(RAD_X,RAD_Z),dark,loop=True)
    spool(c,"Physically_recessed_paper_loudspeaker_cone",((2.17,33.41),(12.04,34.22),(20.96,36.31),
          (30.12,40.03),(34.28,41.17),(34.49,42.69),(31.68,42.82),(22.26,39.51),
          (13.29,37.01),(6.91,36.7),(2.31,36.69)),(RAD_X,RAD_Z),grip)
    spool(c,"Independent_center_speaker_dust_dome",((2.21,37.88),(6.78,37.68),(10.58,37.18),
          (11.12,36.25),(9.85,35.94),(4.27,35.98)),(RAD_X,RAD_Z),dark)
    rr(c,"Dark_dividing_seam_to_speaker_and_dial",5.77,55.,2.19,45.7,1.72,46.99,53.37,dark,xz)

def tuning(c,m):
    wood,face,dark,tin,pale,glass,grip,needle=m
    sx=3.5
    geom(c,DIAL,*skin((-108.7/sx,3.77/sx),((-61./sx,83.11,45.37/sx,13.31,4.63),),
            48.5,53.0,(61.83,105.57),steps=26),face,lambda x,z,y:(x*sx,y,z))
    rr(c,"Warm_satin_faceted_lower_control_zone",-51.22,35.52,56.58,24.88,6.93,46.28,52.88,face,xz)
    rr(c,"Independent_dark_analog_dial_drawer_back",61.,83.11,45.22,13.16,4.18,46.9,48.23,dark,read)
    rr(c,GLASS,61.,83.11,45.12,12.98,4.28,51.77,53.37,glass,read)
    patch=glyph_shapes(marks());batch(c,NUMS,patch,48.17,48.36,pale,read)
    t=[]
    for i in range(21):
        x=29.+3.375*i;h=3.14 if i%4==0 else 1.55
        t.append(((x-.14,82.73),(x+.14,82.73),(x+.14,82.73+h),(x-.14,82.73+h)))
    batch(c,"Actual_21_engraved_geometry_frequency_ticks",t,48.21,48.44,pale)
    draw_pointer(c,69.5,needle,PTR)
    for x,z,n,h in ((36.41,40.12,"Volume",10.59),(80.66,40.12,"Tune",15.45)):
        spool(c,n+"_low_guide_ring",((h-1.,51.55),(h+2.31,51.55),(h+2.43,52.63),(h+1.64,53.8),
              (h-1.83,53.8),(h-2.51,53.1)),(-x,z),tin,loop=True)
        spool(c,n+"_original_warm_tactile_rotary_control",((h-3.49,53.47),(h-1.2,53.85),(h,55.73),
              (h+.09,59.5),(h-.51,64.14),(h-1.64,65.93),(h-2.95,66.36),(h-5.92,66.67),(1.8,66.86)),
              (-x,z),tin,seg=96,knurl={2:.14,3:.32,4:.28})
        rr(c,n+"_physical_index_stripe",x,z+h*.59,.51,2.08,.28,66.15,66.97,dark,read)
    rr(c,"Physical_AM_FM_slide_switch",53.31,20.25,5.44,2.1,1.16,52.29,55.53,grip,read)
    batch(c,"True_reader_AM_FM_switch_labels",glyph_shapes((("AM",38.01,22.47,.42),("FM",61.46,22.47,.42))),52.73,53.02,pale)

def draw_pointer(c,x,m,n):
    rr(c,n,x,83.02,.53,6.02,.201,48.63,49.91,m,read)

def antenna(c,m,extension=False):
    wood,face,dark,tin,pale,glass,grip,needle=m
    x,y,z=ANCHOR
    rr(c,"Rear_molded_antenna_socket_block",x,z,7.88,7.01,4.88,-49.64,-37.71,dark,xz)
    spool(c,"Actual_separate_antenna_pivot_bushing",((3.56,-47.31),(5.77,-47.31),(6.05,-46.32),
          (6.05,-40.11),(5.51,-39.03),(3.58,-39.03)),(x,z),tin,loop=True)
    spool(c,"Actual_transverse_antenna_captured_axle",((1.33,-49.01),(3.28,-48.68),(3.48,-47.99),
          (3.48,-38.19),(3.25,-37.93),(1.85,-37.74)),(x,z),pale)
    th=math.radians(65. if extension else 6.)
    b,d=math.cos(th),math.sin(th)
    def arm(u,v,w):return x-b*w+d*u,y+v,z+d*w+b*u
    ex=69. if extension else 0.
    spool(c,"Antenna01_outer_true_tube",((2.41,0.),(2.93,1.3),(2.93,104.94),(2.52,105.19),
          (2.13,105.19),(2.06,104.94),(2.06,4.05),(2.22,1.14)),(0.,0.),tin,arm,True,seg=76)
    spool(c,"Antenna02_sliding_true_middle_tube",((1.95,9.91),(1.99,10.1),(1.99,111.82),
          (1.87,112.04),(1.61,112.04),(1.54,111.82),(1.54,10.8),(1.61,9.91)),(0.,0.),pale,
          lambda a,b,w:arm(a,b,w+ex),True,seg=76)
    spool(c,"Antenna03_sliding_small_inner_whip",((1.49,17.04),(1.49,117.13),(1.71,117.71),
           (1.93,119.43),(1.68,120.64),(1.17,121.05)),(0.,0.),tin,
           lambda a,b,w:arm(a,b,w+ex*2.),seg=76)

def rear(c,m):
    wood,face,dark,tin,pale,glass,grip,needle=m
    geom(c,REAR,*skin(RX,RS,-48.21,-44.78,(70.31,96.4),steps=17),dark,xz)
    sockets=((63.38,29.52,4.68,4.68,4.68),(84.33,29.52,4.68,4.68,4.68))
    geom(c,"Right_rear_inert_connection_panel_with_true_two_sockets",
         *skin((34.7,74.24,108.4),sockets,-47.1,-44.85,(9.64,102.3),steps=20),dark,xz)
    rr(c,"Straight_dark_spine_between_rear_panels",30.1,57.19,5.04,46.19,4.03,-48.6,-43.92,dark,xz)
    rr(c,"Left_rounded_rear_side_carrier_finishing", -93.8,41.72,13.6,31.21,6.15,-47.66,-44.52,dark,xz)
    rr(c,"Separate_soft_rear_battery_compartment_hatch",-14.73,34.1,64.1,25.9,8.46,-49.24,-45.07,grip,xz)
    rr(c,"Actual_rear_battery_door_tactile_release_latch",-17.73,52.76,8.84,2.67,1.59,-50.25,-48.21,tin,xz)
    for x,n in ((63.38,"DC"),(84.33,"Audio")):
        spool(c,n+"_actual_rear_recessed_connection_socket",((4.91,-48.76),(4.91,-45.31),(4.18,-43.31),
            (2.51,-43.31),(2.37,-44.19),(2.37,-48.7)),(x,29.52),tin,loop=True)
    for x,z,n in ((-93.33,42.35,"Left"),(102.88,44.76,"Right")):
        spool(c,n+"_actual_independent_rear_fastening_head",((.93,-49.04),(2.79,-48.97),(3.19,-48.18),
              (3.08,-47.12),(1.11,-46.95)),(x,z),pale)

def woodmaps(n=1024):
    rng=np.random.default_rng(6411003);p=np.arange(n,dtype=np.float32)/n
    x=p[None,:];y=p[:,None];a=lattice(rng,23,n);b=lattice(rng,178,n)
    u=x+.032*np.sin(y*math.tau+.22)+.011*np.sin(y*math.tau*3.12+.8)+.002*a
    v=(.5+.5*np.sin(math.tau*(43.*u+.26*np.sin(7.*math.tau*u))))**5
    q=(.5+.5*np.sin(math.tau*(162.*u+.36*np.sin(5.*math.tau*u))))**8
    col=(1.+.062*a+.05*v-.109*q+.013*b)[...,None]*np.asarray((.644,.466,.326),dtype=np.float32)
    h=.076*v-.078*q+.016*b
    dx=.149*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))
    dy=.149*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    z=np.sqrt(1.+dx*dx+dy*dy)
    return col,np.stack((.5-.5*dx/z,.5+.5*dy/z,.5+.5/z),axis=-1)

def materials(out):
    wood,b=mat("H064 quartersawn oat-walnut cabinet",.493,(.398,.248,.146))
    nt=wood.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h064walnut_",dir=out) as d:
        for k,r in zip(("BaseColor","Normal"),woodmaps()):
            p=Path(d)/("H064_walnut_"+k+".png");png(p,r)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H064 warm walnut "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name;t=nt.nodes.new("ShaderNodeTexImage");t.image=im;maps.append(t)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap"
    nt.links.new(maps[1].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs["Normal"],b.inputs["Normal"])
    face=mat("H064 muted olive oxidized panel background",.553,(.176,.246,.177),.27)[0]
    dark=mat("H064 cocoa charcoal audio enclosures and dial back",.622,(.073,.088,.066),.23)[0]
    tin=mat("H064 satin warm champagne metal and controls",.459,(.383,.274,.172),.71)[0]
    pale=mat("H064 soft oat-colored radio marker print and pivot",.535,(.677,.572,.368),.04)[0]
    glass,b=mat("H064 slightly warm clear dial scale protective window",.088,(.948,.973,.958))
    b.inputs["Transmission Weight"].default_value=.93;b.inputs["IOR"].default_value=1.47
    grip=mat("H064 quietly dark softened charcoal foot and diaphragm",.767,(.101,.109,.084))[0]
    needle=mat("H064 bright clear ochre physical radio tuning needle",.47,(.613,.278,.112),.12)[0]
    return wood,face,dark,tin,pale,glass,grip,needle

def product(c,m):
    casing(collection("01 • Hollow walnut cabinet and physical loudspeaker",c),m)
    tuning(collection("02 • Real analog indicating mechanism and human-readable face",c),m)
    rear(collection("03 • Rear open ventilation, hatch and physical terminals",c),m)
    antenna(collection("04 • Nested folded telescoping aerial and pivot",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H064 Rainbank • analog-style household broadcast radio",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original appearance-only model, no receiving circuitry or measured RF/audio function."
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


def check_pointer(o,x):
    d=(0.,-1.,0.)
    for u,test in ((x,True),(x-1.2,False),(x+1.2,False)):
        q=cast(o,read(u,84.12,62.),d,19.)
        if (q is not None)!=test:raise ValueError("actual pointer does not match its read-side position")

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} pieces; radio only")
    rows=[]
    req={GRILLE:-20,REAR:-14,DIAL:0,"Right_rear_inert_connection_panel_with_true_two_sockets":-2,
          SHELL:0,"Antenna01_outer_true_tube":0,"Antenna02_sliding_true_middle_tube":0}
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
            if n in req and e!=req[n]:raise ValueError(n+" incorrect real opening count")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for x,z,_,_,_ in GS:
        if cast(obs[GRILLE],(x+.17,58.,z+.06),(0.,-1.,0.),13.) is not None:
            raise ValueError("actual loudspeaker grille slot unexpectedly filled")
    for x,z,_,_,_ in RS:
        if cast(obs[REAR],(x+.13,-55.3,z+.08),(0.,1.,0.),14.) is not None:
            raise ValueError("actual rear ventilation slot unexpectedly filled")
    q=cast(obs["Independent_center_speaker_dust_dome"],(RAD_X+.23,60.,RAD_Z+.21),(0.,-1.,0.),29.)
    if q is None:raise ValueError("real independent recessed speaker dome missing")
    close(q[1],37.88,.044,"dome real front position behind vent")
    for word,u,v,p in marks():
        for x,z,b in glyph_tests(word,u,v,p):
            q=cast(obs[NUMS],read(x,z,62.),(0.,-1.,0.),18.)
            if (q is not None)!=b:raise ValueError("glyph reversed or unreadable: "+word)
    p=cast(obs[GLASS],read(61.1,89.47,62.),(0.,-1.,0.),15.)
    if p is None:raise ValueError("no genuine separate dial window")
    close(p[1],53.37,.041,"actual clear scale face")
    check_pointer(obs[PTR],69.5)
    t=math.radians(6.);bx,by,bz=ANCHOR
    q=(bx+2.*math.cos(t),by+.1,bz-2.*math.sin(t));d=(-math.cos(t),0.,math.sin(t))
    for n in ("Antenna01_outer_true_tube","Antenna02_sliding_true_middle_tube"):
        if cast(obs[n],q,d,126.) is not None:raise ValueError("telescoping sleeve must have through axis")
    if cast(obs["Antenna03_sliding_small_inner_whip"],q,d,128.) is None:
        raise ValueError("whip not physically nested in tubular axis")
    return {"format":label,"passed":True,"parts":rows,"read_right_fm_labels":[a for a,u in READINGS],
            "true_speaker_vents":len(GS),"true_rear_vents":len(RS),"real_nested_antenna_tubes":2,
            "mock_frequency_selection_only":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        packed=[i.name for i in bpy.data.images if i.name.startswith("H064 warm walnut ") and i.packed_file]
        if len(packed)!=2:raise ValueError("two cabinet wood maps must be packed")
        d["packed_wood_maps"]=sorted(packed)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        m=q.get("materials",[])
        trans=[x.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for x in m]
        wood=[x for x in m if x.get("name","").startswith("H064 quartersawn")]
        if len(q.get("meshes",[]))!=EXPECTED or sum(x>.9 for x in trans)!=1 or len(wood)!=1:
            raise ValueError("GLB component count, dial transmission, or wood material")
        if "baseColorTexture" not in wood[0].get("pbrMetallicRoughness",{}) or "normalTexture" not in wood[0]:
            raise ValueError("GLB wood base and normal maps required")
        if len(q.get("images",[]))<2 or any("bufferView" not in im for im in q["images"]):
            raise ValueError("GLB internal textures required")
        if any("TEXCOORD_0" not in p["attributes"] for mm in q["meshes"] for p in mm["primitives"]):
            raise ValueError("GLB UV required")
        d["glb_wood_and_actual_dial_geometry"]=True
    print("H064 QA "+json.dumps(d),flush=True)

def stage(sc,view):
    c=collection("Photo only • dark mint slate domestic table",sc.collection)
    wall,_=mat("Photo only blue-sage mineral wall",.843,(.103,.145,.153))
    floor,_=mat("Photo only cocoa gray slate countertop",.783,(.158,.144,.115))
    y0,y1=(416.1,443.8) if view=="rear" else (-421.4,-397.7)
    coat_rect(c,"Photo only soft teal room background",-695.,695.,y0,y1,-18.7,720.,wall,r=8.7,ed=0.)
    coat_rect(c,"Photo only warm neutral living room shelf",-799.,799.,-643.,622.,-25.,-.18,floor,r=12.6,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view in ("tune","antenna") and a.format!="blend":raise ValueError("alternate view uses native named materials")
    load(a);sc=bpy.context.scene
    if a.view=="tune":
        o=sc.objects[PTR];o.matrix_world=Matrix.Translation(Vector((.0135,0.,0.)))@o.matrix_world
        bpy.context.view_layer.update();check_pointer(o,56.0)
    if a.view=="antenna":
        c=bpy.data.collections["04 • Nested folded telescoping aerial and pivot"]
        for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
        m=[bpy.data.materials[n] for n in (
            "H064 quartersawn oat-walnut cabinet","H064 muted olive oxidized panel background",
            "H064 cocoa charcoal audio enclosures and dial back","H064 satin warm champagne metal and controls",
            "H064 soft oat-colored radio marker print and pivot","H064 slightly warm clear dial scale protective window",
            "H064 quietly dark softened charcoal foot and diaphragm","H064 bright clear ochre physical radio tuning needle")]
        antenna(c,m,True)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.12 if a.view=="antenna" else .79))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.10
    sc.world=bpy.data.worlds.new("Photo only • soft low morning room");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.46,.542,.576,1.)
    bg.inputs["Strength"].default_value=.32
    for label,p,w,ws,hs,col,look in (
        ("Warm side metallic rim key",(-.158,.18,.232),8.34,.092,.167,(1.,.854,.717),(.0,.034,.061)),
        ("Natural pale dial shade side fill",(.148,.203,.134),4.61,.074,.139,(.852,.938,1.),(-.054,.048,.078)),
        ("Long rear-edge grain wash",(-.111,-.156,.229),7.05,.099,.162,(1.,.916,.764),(.0,-.014,.081)),
        ("Subtle antenna catchlight",(.077,.053,.333),3.62,.084,.114,(.941,.959,1.),(.042,-.039,.162))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view in ("dial","tune"):pos,look,zoom=(-.079,.272,.126),(-.06,.054,.084),.112
    elif a.view=="speaker":pos,look,zoom=(.198,.193,.106),(.055,.048,.060),.152
    elif a.view=="rear":pos,look,zoom=(.089,-.313,.179),(.0,-.038,.067),.302
    elif a.view=="antenna":pos,look,zoom=(-.051,.389,.224),(.018,.0,.174),.406
    else:pos,look,zoom=(-.158,.316,.182),(.0,.011,.064),.315
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
