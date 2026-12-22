"""H065 • Cinder Deck original home compact-disc player with sliding dual-well tray.
Functional references only; not replicas, audio or a working optical mechanism:
https://manuals.denon.com/dcd600ne/eu/en/YRWWSYjcyydobo.php
https://europe.yamaha.com/en/audio/home-audio/products/hifi-components/cd-s303/
A real front mouth, telescoped side rails, separate optical housing below the tray,
real 12 and 8 cm recesses and reader-correct display. Disc is photo scenery only.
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
from h038_loam_room_thermostat import skin,onhole

ID="H065"
REFS=("https://manuals.denon.com/dcd600ne/eu/en/YRWWSYjcyydobo.php",
      "https://europe.yamaha.com/en/audio/home-audio/products/hifi-components/cd-s303/")
X0=69.2
CY=46.75
PULL=147.6
MOUTH="Inert_front_metal_fascia_with_real_tray_passage"
TRAY="Toward_front_true_dual_recess_disc_tray_and_open_read_slot"
WINDOW="Genuinely_recessed_independent_low_glare_display_cover"
GLYPH="Actual_right_reading_CD_track_and_time_display_geometry"
REAR="Pierced_black_rear_connector_and_vent_panel"
MOV=("Movable_tray_front_separate_door_panel","Movable_tray_front_lower_felt_edge_lip",TRAY,
     "L_tray_inward_end_sliding_rail","R_tray_inward_end_sliding_rail",
     "L_tray_distal_direct_bushing","R_tray_distal_direct_bushing","Actual_moving_rack_reference_strip",
     "L_tray_rail_to_inward_mount_floating_web","R_tray_rail_to_inward_mount_floating_web")
EXPECTED=48
FONT={
"C":"01111/10000/10000/10000/10000/10000/01111",
"D":"11110/10001/10001/10001/10001/10001/11110",
"0":"01110/10001/10011/10101/11001/10001/01110",
"1":"00100/01100/00100/00100/00100/00100/01110",
"2":"01110/10001/00001/00010/00100/01000/11111",
"3":"11110/00001/00001/01110/00001/00001/11110",
"7":"11111/00001/00010/00100/01000/01000/01000",
":":"00000/00100/00100/00000/00100/00100/00000"}
SPEC=(("CD",18.62,42.89,.70),("03",44.73,43.14,.98),("02:17",73.2,43.1,.98))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","open","loaded","display","rails","rear"),default="hero")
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
def yz(y,z,d):return d,y,z

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*p) for p in v],f,uv,m,c,(0.,0.))

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return geom(c,n,*blank(rounded(x-w,x+w,y-h,y+h,r),flat(a),flat(b)),m,frame)

def cap(c,n,x,y,a,b,ra,ri,m,frame=None):
    q=(annulus(x,y,ra,ri,a,b,n=92) if ri>0. else blank(circle(x,y,ra,92),flat(a),flat(b)))
    return geom(c,n,*q,m,frame)

def print_body(c,n,parts,a,b,m,frame=read):
    v=[];f=[];u=[]
    for p in parts:
        vv,ff,uu=blank(p,flat(a),flat(b));k=len(v)
        v.extend(vv);f.extend(tuple(k+i for i in q) for q in ff);u.extend(uu)
    return geom(c,n,v,f,u,m,frame)

def glyph_tests(word,x,z,d):
    for i,ch in enumerate(word):
        for r,ln in enumerate(FONT[ch].split("/")):
            for k,b in enumerate(ln):
                yield x+(i*6+k)*d,z-r*d,b=="1"

def glyphs(c,m):
    parts=[]
    for word,x,z,d in SPEC:
        for u,v,b in glyph_tests(word,x,z,d):
            if b:
                h=.419*d;parts.append(((u-h,v-h),(u+h,v-h),(u+h,v+h),(u-h,v+h)))
    print_body(c,GLYPH,parts,117.12,117.64,m)

def contour(c,n,rows,m,wood=False):
    v=[];f=[];uv=[]
    for x,y,w,h,r,z in rows:v.extend((a,b,z) for a,b in rounded(x-w,x+w,y-h,y+h,r))
    k=len(v)//len(rows)
    for j in range(len(rows)-1):
        a=j*k;b=a+k
        for i in range(k):
            q=(i+1)%k;face=(a+i,a+q,b+q,b+i);f.append(face)
            if wood:uv.append(tuple((v[x][2]/147.+v[x][0]/226.,v[x][1]/235.) for x in face))
            else:uv.append(((i/k,j/len(rows)),((i+1)/k,j/len(rows)),((i+1)/k,(j+1)/len(rows)),(i/k,(j+1)/len(rows))))
    k0=len(f)
    for q in (tuple(range(k-1,-1,-1)),tuple(range((len(rows)-1)*k,len(rows)*k))):
        f.append(q);uv.append([(.5+v[j][0]/336.,.5+v[j][1]/251.) for j in q])
    o=geom(c,n,v,f,uv,m)
    for p in o.data.polygons:p.use_smooth=p.index<k0
    return o

def cabinet(c,m):
    metal,wood,dark,amber,optic,green,steel,rubber=m
    contour(c,"Main_deep_olive_sheetmetal_undershell",
          ((0.,0.,149.5,114.72,10.7,7.35),(0.,0.,152.3,117.98,12.7,8.6),(0.,0.,156.65,120.13,14.32,11.89),
           (0.,0.,156.87,120.11,14.32,18.97),(0.,0.,156.2,119.7,14.13,19.64)),dark)
    contour(c,"Independent_satin_olive_folded_upper_shell",
          ((0.,0.,156.44,118.85,13.42,58.92),(0.,0.,158.31,121.2,14.38,61.58),
           (0.,0.,158.3,121.1,14.19,65.59),(0.,0.,156.76,119.67,13.08,69.19),
           (0.,0.,155.58,118.36,12.81,70.44)),metal)
    for s,n in ((-1.,"L"),(1.,"R")):
        x=s*156.1
        contour(c,n+"_independent_quarter_walnut_curved_shoulder",
          ((x,0.,5.24,110.34,4.39,12.87),(x,0.,8.66,113.47,7.16,15.97),
           (x,0.,9.21,116.06,7.93,22.86),(x,0.,9.22,116.18,8.21,53.49),
           (x,0.,8.73,114.65,7.33,59.73),(x,0.,6.43,112.89,5.64,65.21)),wood,True)
        rr(c,n+"_actual_internal_slim_drawer_unit_sidewall",s*146.32,0.,3.11,112.43,2.3,17.99,62.21,dark)
    for i,(x,y) in enumerate(((-125.,-96.),(125.,-96.),(-125.,93.),(125.,93.))):
        rr(c,"Floor_separate_soft_cabinet_foot_"+str(i+1),x,y,15.75,10.64,6.14,0.,8.18,rubber)
    # Deliberate housing underlay, not visible as a false solid drawer face.
    rr(c,"Actual_under_tray_interior_metal_utility_chassis",51.83,4.04,98.39,111.73,8.78,15.14,23.82,dark)

def face(c,m):
    metal,wood,dark,amber,optic,green,steel,rubber=m
    f=12.
    geom(c,MOUTH,*skin((-9.75/f,157.59/f),((X0/f,39.1,73.07/f,13.3,2.22),),
          118.47,124.38,(19.31,63.02),steps=23),metal,lambda x,z,y:(x*f,y,z))
    # Exact independently pierced right-reading display rebate.
    f=5.
    geom(c,"Front_dark_display_chamber_pierced_right_panel",
         *skin((-154./f,-10.81/f),((-68.8/f,40.81,53./f,12.58,3.26),),
               118.4,124.39,(19.23,63.1),steps=22),metal,lambda x,z,y:(x*f,y,z))
    rr(c,"Unlit_dark_recessed_alphabet_display_background",68.8,40.81,52.83,12.18,3.16,115.72,117.15,dark,read)
    rr(c,WINDOW,68.8,40.81,52.11,11.82,3.16,121.15,123.87,optic,read)
    glyphs(c,green)
    rr(c,"Continuous_front_subfacet_control_row",0.,13.99,155.77,6.02,3.77,117.71,124.39,dark,xz)
    for i,x in enumerate((16.,34.7,53.4,72.11,90.82)):
        rr(c,"Physical_champagne_independent_transport_key_"+str(i+1),x,13.58,5.62,2.94,1.32,123.73,126.31,amber,read)
    rr(c,"Distinct_left_inset_standby_button",138.61,35.29,6.12,6.09,4.48,123.82,127.23,amber,read)
    print_body(c,"Low_profile_minor_play_stop_and_eject_icon_inlays",[
        ((14.5,12.01),(14.5,15.12),(17.85,13.55)),((33.29,12.25),(35.81,12.25),(35.81,14.77),(33.29,14.77)),
        ((51.9,13.08),(54.94,13.08),(53.42,15.02)),((70.66,13.02),(73.54,13.02),(72.11,15.22)),
        ((89.51,12.65),(92.13,12.65),(90.82,14.91))],126.15,126.49,dark,read)

def tray_surface():
    # Order is from the exterior underside through the stepped seating rims and
    # around the actual rectangular optic slot. Single continuous closed annulus.
    row=(("r",66.05,73.3,6.02,44.32,34.1),("r",67.7,74.06,6.52,44.32,35.19),
         ("r",67.77,74.07,6.51,44.32,39.31),("r",67.13,73.36,6.13,44.32,40.86),
         ("c",61.25,0.,0.,CY,40.83),("c",60.66,0.,0.,CY,39.85),("c",60.28,0.,0.,CY,38.65),
         ("c",41.22,0.,0.,CY,38.65),("c",40.62,0.,0.,CY,38.33),("c",40.39,0.,0.,CY,37.38),
         ("c",39.69,0.,0.,CY,36.97),("r",6.15,27.71,4.4,CY,36.97),
         ("r",5.8,27.03,4.14,CY,36.4),("r",5.87,27.05,4.18,CY,34.68),
         ("r",6.28,27.48,4.39,CY,34.19))
    v=[];f=[];uv=[];N=144
    for typ,w,h,r,y,z in row:
        for i in range(N):
            t=i*math.tau/N;u=math.cos(t);v0=math.sin(t)
            if typ=="r":a,b=onhole(u,v0,(X0,y,w,h,r))
            else:a,b=X0+w*u,y+w*v0
            v.append((a,b,z))
    for j in range(len(row)):
        a=j*N;b=(j+1)%len(row)*N
        for i in range(N):
            q=(i+1)%N;g=(a+i,a+q,b+q,b+i);f.append(g)
            uv.append([(v[k][0]/215.,v[k][1]/241.) for k in g])
    return v,f,uv

def drawer(c,m):
    metal,wood,dark,amber,optic,green,steel,rubber=m
    geom(c,TRAY,*tray_surface(),dark)
    rr(c,"Movable_tray_front_separate_door_panel",X0,41.31,69.31,7.42,4.44,121.28,124.85,amber,xz)
    rr(c,"Movable_tray_front_lower_felt_edge_lip",X0,35.58,66.86,1.06,.79,122.18,124.91,rubber,xz)
    # Fixed steel guide channel surrounding each independent sliding tongue.
    p=((-2.99,27.01),(3.33,27.01),(4.21,28.01),(4.23,35.32),(3.31,35.81),
       (-2.82,35.81),(-3.42,35.21),(-3.42,33.84),(1.9,33.84),(2.11,33.48),
       (2.11,29.91),(1.82,29.5),(-3.20,29.5),(-3.41,29.06),(-3.41,27.8))
    for i,(s,n) in enumerate(((-1.,"L"),(1.,"R"))):
        x=X0+s*63.91
        # Guide profile orientation is mirrored on right and the clearance datum is unchanged.
        geom(c,n+"_fixed_real_C_guide_channel",*blank([(s*a+x,z-3.2) for a,z in p],flat(-115.6),flat(118.12)),steel,xz)
        rr(c,n+"_tray_inward_end_sliding_rail",x-s*.3,0.02,1.87,105.52,1.35,26.84,29.7,amber)
        rr(c,n+"_tray_distal_direct_bushing",x-s*5.03,51.19,1.43,51.73,1.24,28.42,34.55,dark)
        rr(c,n+"_tray_rail_to_inward_mount_floating_web",x-s*3.04,49.84,2.57,52.37,1.17,28.14,29.21,steel)
    # The underside strip is decorative unpowered mechanism and moves with the tray.
    rr(c,"Actual_moving_rack_reference_strip",X0+33.04,11.84,3.72,94.12,2.63,30.11,34.5,dark)
    rr(c,"Separate_inert_optical_pickup_slider_module",X0,46.11,10.91,24.57,4.33,24.61,28.87,steel)
    cap(c,"Tiny_physically_independent_optical_pickup_lens",X0,45.7,28.49,30.18,3.38,0.,optic)
    rr(c,"Raised_spindle_guard_below_disc_plane",X0,46.75,6.15,6.16,3.02,28.78,31.61,dark)

def back(c,m):
    metal,wood,dark,amber,optic,green,steel,rubber=m
    limits=tuple(-146.9+i*20.51 for i in range(15))
    holes=tuple(((a+b)*.5,53.9,4.27,4.96,3.25) for a,b in zip(limits,limits[1:]))
    geom(c,REAR,*skin(limits,holes,-122.1,-118.37,(46.15,62.62),steps=16),dark,xz)
    rr(c,"Lower_rear_recessed_connector_support_plate",0.,27.08,146.87,18.2,6.47,-121.79,-117.31,dark,xz)
    for x,n in ((-88.23,"L"),(-65.33,"R"),(69.11,"Digital")):
        cap(c,n+"_separate_protected_illustrative_output_socket",x,26.13,-124.57,-118.53,5.18,2.34,steel,xz)
        cap(c,n+"_contact_free_visual_socket_inner_ring",x,26.13,-124.01,-120.67,3.6,1.59,
            amber if n!="R" else rubber,xz)
    rr(c,"Recessed_rear_unpowered_inlet_appearance",112.27,27.28,10.83,7.01,3.58,-124.03,-119.66,rubber,xz)

def pbr(n=1024):
    r=np.random.default_rng(651032)
    k=np.arange(n,dtype=np.float32)/n;u=k[None,:];v=k[:,None]
    a=lattice(r,32,n);b=lattice(r,178,n)
    x=u+.046*np.sin(v*math.tau+.12)+.009*np.sin(3.*v*math.tau)+.0019*a
    bands=(.5+.5*np.sin(math.tau*(49.*x+.33*np.sin(7.*math.tau*x))))**4
    pores=(.5+.5*np.sin(math.tau*(147.*x+.46*np.sin(4.*math.tau*x))))**8
    col=(1.+.052*a+.061*bands-.146*pores+.024*b)[...,None]*np.array((.642,.455,.313),dtype=np.float32)
    h=.054*bands-.1*pores+.022*b
    dx=.17*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))
    dy=.17*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    z=np.sqrt(1.+dx*dx+dy*dy)
    return col,np.stack((.5-.5*dx/z,.5+.5*dy/z,.5+.5/z),axis=-1)

def materials(out):
    metal=mat("H065 satin dark olive main outer metal",.441,(.173,.211,.152),.65)[0]
    wood,b=mat("H065 warm walnut side veneer",.529,(.352,.205,.103))
    nt=wood.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h065walnut_",dir=out) as d:
        for k,r in zip(("BaseColor","Normal"),pbr()):
            p=Path(d)/("H065_walnut_"+k+".png");png(p,r)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H065 warm walnut "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im;maps.append(t)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap"
    nt.links.new(maps[1].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs["Normal"],b.inputs["Normal"])
    dark=mat("H065 smoky charcoal guide and tray polymer",.584,(.079,.092,.073),.13)[0]
    amber=mat("H065 quiet warm champagne alloy touch points",.42,(.402,.272,.163),.69)[0]
    lens,b=mat("H065 slightly smoked low-reflectance optical layers",.101,(.854,.905,.878))
    b.inputs["Transmission Weight"].default_value=.92;b.inputs["IOR"].default_value=1.459
    green,b=mat("H065 olive amber display geometric characters",.487,(.732,.637,.359))
    b.inputs["Emission Color"].default_value=(.858,.763,.473,1.);b.inputs["Emission Strength"].default_value=.18
    steel=mat("H065 quiet satin steel actual track and connector hardware",.464,(.402,.397,.327),.62)[0]
    rubber=mat("H065 olive black rubber feet and drawer dampers",.744,(.068,.075,.052))[0]
    return metal,wood,dark,amber,lens,green,steel,rubber

def product(c,m):
    cabinet(collection("01 • Real floor enclosure and visible warm cabinet cheeks",c),m)
    face(collection("02 • Separate optical display, controls and real drawer mouth",c),m)
    drawer(collection("03 • Two physically separate sliding relations and dual-disc tray",c),m)
    back(collection("04 • Pierced rear vents and independent analog faces",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H065 Cinder Deck • single-tray household CD player",sc.collection)
    c["references"]=list(REFS);c["scope"]="Actual model openings and visual mechanism only. No electronics, optical tracking or sound output claims."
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


def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} mesh components vs {EXPECTED}. No optical media prop belongs to asset.")
    rows=[]
    topologies={TRAY:0,MOUTH:0,"Front_dark_display_chamber_pierced_right_panel":0,REAR:-26}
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
            if n in topologies and e!=topologies[n]:raise ValueError(n+" real opening count")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for x in (X0-61.,X0+.31,X0+61.):
        for z in (27.3,34.6,41.2,47.3):
            if cast(obs[MOUTH],(x,132.,z),(0.,-1.,0.),16.) is not None:
                raise ValueError("actual tray or guide crosses solid front fascia")
    q=cast(obs[TRAY],(X0+.23,CY+.2,49.),(0.,0.,-1.),18.)
    if q is not None:raise ValueError("actual pickup passage obstructed")
    h=[]
    for r,v in ((49.3,38.65),(34.11,36.97)):
        p=cast(obs[TRAY],(X0+r,CY+.15,49.),(0.,0.,-1.),17.)
        if p is None:raise ValueError("physical concentric seating ledge missing")
        close(p[2],v,.047,"real two different disc seat elevations");h.append(p[2])
    for word,x,z,d in SPEC:
        for u,v,b in glyph_tests(word,x,z,d):
            hit=cast(obs[GLYPH],read(u,v,130.),(0.,-1.,0.),16.)
            if (hit is not None)!=b:raise ValueError("correct front reading geometry missing: "+word)
    for s,n in ((-1.,"L"),(1.,"R")):
        q=cast(obs[n+"_fixed_real_C_guide_channel"],(X0+s*(63.91-.3),124.,28.55),(0.,-1.,0.),227.)
        if q is not None:raise ValueError("guide cavity cannot be filled along the tongue axis")
        op=obs[n+"_tray_inward_end_sliding_rail"]
        lo=1000.*min((op.matrix_world@v.co).y for v in op.data.vertices)
        fi=obs[n+"_fixed_real_C_guide_channel"]
        hi=1000.*max((fi.matrix_world@v.co).y for v in fi.data.vertices)
        if hi-(lo+PULL)<70.:raise ValueError("tray must retain robust slide overlap in render geometry")
    return {"format":label,"passed":True,"parts":rows,"real_dual_recess_depth_delta_mm":round(h[0]-h[1],3),
            "visual_guide_travel_mm":PULL,"two_true_fixed_and_moving_rail_pairs":True,
            "normal_reading_display_example":"CD 03 02:17","disc_photo_only":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        packed=[i.name for i in bpy.data.images if i.name.startswith("H065 warm walnut ") and i.packed_file]
        if len(packed)!=2:raise ValueError("baked cabinet materials must be packed")
        d["packed_wood_rasters"]=sorted(packed)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        m=q.get("materials",[])
        trs=[x.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for x in m]
        wood=[x for x in m if x.get("name","").startswith("H065 warm walnut")]
        if len(q.get("meshes",[]))!=EXPECTED or sum(x>.9 for x in trs)!=1 or len(wood)!=1:
            raise ValueError("asset GLB optics, walnut or separate components lost")
        if "baseColorTexture" not in wood[0].get("pbrMetallicRoughness",{}) or "normalTexture" not in wood[0]:
            raise ValueError("GLB veneer color and normal maps")
        if len(q.get("images",[]))<2 or any("bufferView" not in im for im in q["images"]):
            raise ValueError("GLB raster embedding required")
        if any("TEXCOORD_0" not in p["attributes"] for mm in q["meshes"] for p in mm["primitives"]):
            raise ValueError("missing GLB mesh UV")
        d["glb_wood_optics_and_openings"]=True
    print("H065 QA "+json.dumps(d),flush=True)

def disc(c):
    # Only a use photograph gets a generic visible disc, not a playable medium.
    s,_=mat("Photo only smoked silver play-distance reference disc",.323,(.459,.499,.466),.75)
    p,_=mat("Photo only subtle original misty olive disc label",.597,(.283,.379,.271))
    o,_=mat("Photo only apricot-tone abstract centre label accents",.627,(.532,.322,.194))
    v,_=mat("Photo only small graphite disc-edge alignment zone",.392,(.161,.201,.166),.51)
    # Label support rests on the outer CD ledge at z=38.65. There is no media in
    # stored BLEND or GLB, and no customer/brand art.
    cx=X0;cy=CY+PULL
    cap(c,"Photo only native standard envelope medium witness",cx,cy,38.66,39.83,59.99,7.48,s)
    cap(c,"Photo only original recessed olive disc print",cx,cy,39.81,39.91,52.46,19.66,p)
    cap(c,"Photo only understated pressing hairline",cx,cy,39.91,39.977,46.16,45.87,o)
    cap(c,"Photo only second narrow warm line",cx,cy,39.91,39.965,31.73,30.98,o)
    cap(c,"Photo only dark central playing exclusion",cx,cy,39.81,39.92,16.87,9.91,v)

def stage(sc,view):
    c=collection("Photo only • warm charcoal shelf and listening context",sc.collection)
    floor,_=mat("Photo only cocoa-gray media cabinet shelf",.813,(.154,.145,.116))
    wall,_=mat("Photo only medium-dark blue-gray living wall",.831,(.104,.152,.161))
    a,b=(571.2,597.4) if view=="rear" else (-528.7,-503.24)
    coat_rect(c,"Photo only uninterrupted warm listening shelf",-1030.,1030.,-739.,819.,-24.2,-.18,
              floor,r=9.21,ed=0.)
    coat_rect(c,"Photo only tastefully deep mineral wall",-1010.5,1010.5,a,b,-39.5,694.,
              wall,r=10.11,ed=0.)
    if view=="loaded":disc(c)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view in ("open","loaded","rails"):
        t=PULL*.001 if a.view!="rails" else .100
        tr=Matrix.Translation(Vector((0.,t,0.)))
        for n in MOV:
            o=sc.objects[n];o.matrix_world=tr@o.matrix_world
        if a.view=="rails":
            o=sc.objects["Independent_satin_olive_folded_upper_shell"];bpy.data.objects.remove(o,do_unlink=True)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=13;sc.cycles.transmission_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.94 if a.view in ("open","loaded","rails") else .74))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.17
    sc.world=bpy.data.worlds.new("Photo only • warm dawn spill into dark living media shelf");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.448,.535,.584,1.)
    bg.inputs["Strength"].default_value=.33
    for label,p,w,ws,hs,col,look in (
        ("Warm grain side strip",(-.237,.223,.294),12.6,.141,.266,(1.,.857,.72),(-.017,.06,.038)),
        ("Cool drawn slots and graphite edge",(.291,.214,.159),7.3,.089,.201,(.827,.929,1.),(.108,.07,.037)),
        ("Brushed olive rear separation",(.15,-.251,.299),9.4,.138,.228,(1.,.915,.788),(.0,-.069,.04)),
        ("Small directional eject shelf fill",(-.083,.268,.132),4.11,.095,.112,(.942,.952,1.),(.05,.173,.039))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="display":pos,look,zoom=(-.12,.349,.092),(-.056,.111,.037),.187
    elif a.view=="rear":pos,look,zoom=(.093,-.475,.235),(.003,-.066,.038),.421
    elif a.view=="rails":pos,look,zoom=(.227,.36,.349),(.071,.082,.047),.387
    elif a.view=="loaded":pos,look,zoom=(.231,.565,.451),(.056,.082,.037),.499
    elif a.view=="open":pos,look,zoom=(.168,.374,.372),(.047,.079,.045),.455
    else:pos,look,zoom=(-.16,.434,.272),(.0,.011,.045),.428
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
