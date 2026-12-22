"""H044 • Stillwater, original tabletop digital photo frame.
Functional typology references only:
https://auraframes.com/digital-frames/color/carver-sea-salt
https://www.nixplay.com/pages/nixplay-smart-photo-frame-10-1-inch-touch-tech-specs
Original procedurally painted still-water artwork, no outside or personal photos.
Editable enclosure, kickstand and cable; not electronic or wiring specifications.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H044"
REFS=("https://auraframes.com/digital-frames/color/carver-sea-salt",
      "https://www.nixplay.com/pages/nixplay-smart-photo-frame-10-1-inch-touch-tech-specs")
DISPLAY="Active_antiglare_digital_display_with_original_image"
BACKVENT="Upper_rear_cover_with_16_through_cooling_slots"
BACKPORT="Lower_rear_cover_with_real_power_and_service_ports"
PK="H044 Veneer "
ART="H044 Stillwater • original 1920x1200 display"
TH=math.radians(13.)
C=math.cos(TH);S=math.sin(TH);BASE=8.
MZ=87.88
PH=(39.8,43.)
PIV=(0.,-39.71,111.42)
ELB=(0.,-107.3,7.35)
EXPECTED=36
RAILS=("Right","Top","Left","Bottom")

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","rear","port","detail","sleep","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep revisions on the local Studio path")
    return a

def incl(x,z,d):return x,d*C-z*S,BASE+z*C+d*S

def proj(p):
    x,y,z=p;z-=BASE
    return x,z*C-y*S,y*C+z*S

def solid_with(c,n,vu,m,pose=incl):
    v,f,u=vu
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def pane(c,n,w,h,d0,d1,r,m,cz=MZ,xc=0.):
    p=rounded(xc-w,xc+w,cz-h,cz+h,r)
    return solid_with(c,n,blank(p,flat(d0),flat(d1)),m)

def frame_path(rows):
    return [[(x,z,d) for x,z in rounded(-w,w,MZ-h,MZ+h,r)] for w,h,r,d in rows]

def ring(c,n,m,rows,tile=None):
    seq=frame_path(rows)
    if tile is None:
        shape=seq;loop=True
    else:
        loop=False;start=4+9*tile
        shape=[]
        for q in seq:
            a=[q[i%36] for i in range(start,start+10)]
            for j,j2 in ((0,1),(-1,-2)):
                p=a[j];b=a[j2];s=.067/math.dist(p,b)
                a[j]=tuple(u+(v-u)*s for u,v in zip(p,b))
            shape.append(a)
    k=len(shape[0]);v=[p for q in shape for p in q];f=[]
    for row in range(len(shape)):
        a=row*k;b=((row+1)%len(shape))*k
        for j in range(k if loop else k-1):
            q=(j+1)%k;f.append((a+j,a+q,b+q,b+j))
    if not loop:
        f.append(tuple(k*i for i in range(len(shape))))
        f.append(tuple(k*i+k-1 for i in range(len(shape))))
    u=[]
    for p in f:
        if tile is not None and tile%2==1:
            u.append([(v[i][1]/179.+.11*tile,.5+v[i][0]/104.+v[i][2]/112.) for i in p])
        else:
            u.append([(.5+v[i][0]/255.+.066*(tile or 0),v[i][1]/175.+v[i][2]/119.) for i in p])
    return solid_with(c,n,(v,f,u),m)

def housing(c,m):
    wood,matte,case,metal,seal,glass,dark=m
    rows=((124.53,85.91,10.1,-8.4),(125.75,87.08,10.9,-6.69),(126.62,87.96,11.65,-4.36),
          (126.62,87.96,11.65,13.0),(126.27,87.61,11.44,14.81),(125.12,86.48,10.97,16.4),
          (123.59,84.95,10.41,17.1),(114.69,75.44,6.98,17.1),(112.49,73.31,5.15,15.56),
          (112.43,73.22,5.13,11.4),(114.31,75.09,6.36,-6.24),(116.97,77.71,7.31,-8.4))
    for i,tag in enumerate(("Top","Left","Bottom","Right")):
        ring(c,tag+"_separate_mitred_oiled_wood_rail",wood,rows,i)
    ring(c,"Independent_linen_color_rebate_around_active_area",matte,
         ((114.2,75.15,6.3,13.6),(114.2,75.15,6.3,15.88),(113.2,74.21,5.94,16.38),
          (108.0,68.28,4.32,16.38),(106.85,67.06,3.83,14.86),(106.85,67.06,3.83,13.32)))
    v,f,u=blank(rounded(-107.66,107.66,MZ-67.32,MZ+67.32,3.88),flat(13.19),flat(14.46))
    # Front camera points -Y, with image-right at world -X.
    uv=[[((107.66-v[i][0])/215.32,(v[i][1]-MZ+67.32)/134.64) for i in q] for q in f]
    solid_with(c,DISPLAY,(v,f,uv),glass)
    pane(c,"Recessed_LCD_lightguide_cassette",111.3,71.97,3.21,13.28,5.32,dark)
    ring(c,"Black_silicone_back_case_perimeter_rebate",seal,
         ((117.88,76.49,8.07,-8.41),(117.88,76.49,8.07,-7.22),
          (113.46,73.27,6.23,-7.22),(113.46,73.27,6.23,-8.41)))
    for x,tag in ((-86.3,"L"),(86.3,"R")):
        coat_rect(c,tag+"_protective_front_table_contact",x-14.2,x+14.2,-6.58,4.9,0.,8.89,seal,r=3.5,ed=0.)

def vent_bounds():return tuple(-113.83+j*227.66/16. for j in range(17))

def body(c,m):
    wood,matte,case,metal,seal,glass,dark=m
    b=vent_bounds()
    sockets=[((a+d)/2.,145.64,2.14,5.98,1.97) for a,d in zip(b,b[1:])]
    solid_with(c,BACKVENT,skin(b,sockets,-11.39,-9.16,(128.11,162.72),steps=10),case)
    solid_with(c,BACKPORT,skin((-113.83,0.,113.83),((-61.1,48.3,3.68,3.68,3.68),(*PH,5.58,5.58,5.58)),
                              -11.63,-8.91,(14.2,128.26),steps=21),case)
    for j,x in enumerate((-83.8,-28.65,28.65,83.8),1):
        pane(c,f"Dark_internal_convection_guide_{j}",15.8,1.35,-7.85,-5.5,1.11,dark,145.8,x)
    for name,x,z in (("Upper_previous",100.72,105.4),("Lower_mode",100.72,90.8)):
        pane(c,name+"_back_tactile_button",3.6,4.19,-13.67,-11.38,1.86,seal,z,x)
    x,z=PH
    solid_with(c,"Recessed_open_power_port_metal_bezel",annulus(x,z,5.13,2.98,-12.13,-9.25,64),metal)
    solid_with(c,"Deep_open_power_port_insulation",annulus(x,z,4.82,3.0,-9.53,-5.21,64),seal)

def cylx(c,n,x0,x1,y,z,r,m,ir=0.,N=64):
    k=annulus(y,z,r,ir,x0,x1,N) if ir else blank(circle(y,z,r,N),flat(x0),flat(x1))
    return solid_with(c,n,k,m,lambda y,z,x:(x,y,z))

def kick(c,m):
    wood,matte,case,metal,seal,glass,dark=m
    pane(c,"Back_captive_kickstand_saddle_base",32.6,14.3,-20.85,-11.2,6.2,case,109.0)
    y,z=PIV[1:]
    cylx(c,"Split_hollow_hinge_axis_tube",-25.47,25.47,y,z,6.38,metal,3.41)
    cylx(c,"Independent_hinge_shaft",-31.02,31.02,y,z,3.26,metal)
    for s,tag in ((-1.,"L"),(1.,"R")):
        a,b=sorted((s*29.97,s*32.6));cylx(c,tag+"_captive_hinge_axis_cap",a,b,y,z,4.84,case)
        a,b=sorted((s*21.79,s*29.83));cylx(c,tag+"_open_eye_hinge_stand_lug",a,b,y,z,6.58,case,3.46)
    v=[];f=[];q=36
    dy,dz=ELB[1]-y,ELB[2]-z;L=math.hypot(dy,dz)
    ny,nz=-dz/L,dy/L
    for f0,w in ((.015,26.3),(.04,27.2),(.14,32.2),(.27,33.4),(.62,31.4),(.88,25.7),(.977,23.7),(1.,22.1)):
        for x,n in rounded(-w,w,-4.98,4.98,3.23):
            v.append((x,y+dy*f0+ny*n,z+dz*f0+nz*n))
    f.append(tuple(range(q-1,-1,-1)))
    for i in range(len(v)//q-1):
        for j in range(q):
            b=(j+1)%q;a=i*q
            f.append((a+j,a+b,a+b+q,a+j+q))
    f.append(tuple(range(len(v)-q,len(v))))
    u=[[(.5+v[i][0]/73.,v[i][2]/115.) for i in p] for p in f]
    solid("Fold_back_tapered_cast_easel_stand",v,f,u,case,c,(0.,0.))
    coat_rect(c,"Separate_rear_contact_shoe",-27.25,27.25,-124.4,-101.5,3.5,9.27,case,r=6.1,ed=0.)
    coat_rect(c,"Rear_easel_rubber_contact_at_table",-29.46,29.46,-126.9,-100.1,0.,4.27,seal,r=6.3,ed=0.)

def cable_points():
    x,z=PH
    return [incl(x,z,-13.5),incl(x,z,-22.0),(42.2,-35.65,43.65),(47.8,-43.3,38.3),
            (52.7,-49.3,32.51),(55.,-55.3,27.74),(55.8,-64.1,22.1),
            (60.1,-76.4,16.5),(69.5,-93.8,9.6),(82.04,-113.2,3.7),
            (94.86,-133.6,2.1),(112.17,-152.4,2.1),(139.95,-160.98,2.42),
            (161.36,-160.98,2.69)]

def keeper_pose():
    points=cable_points();k=5
    p=Vector(points[k]);d=(Vector(points[k+1])-Vector(points[k-1])).normalized()
    a=Vector((1.,0.,0.));a=(a-d*d.dot(a)).normalized();b=d.cross(a)
    return p,a,b,d

def lead(c,m):
    wood,matte,case,metal,seal,glass,dark=m
    x,z=PH
    brass=blank(circle(x,z,4.05,56),flat(-23.94),flat(-12.52))
    solid_with(c,"Low_voltage_barrel_molded_strain_relief",brass,seal)
    pipe(c,"Soft_low_voltage_lead_routed_behind_easel",cable_points(),1.73,seal,True,reference=(1,0,0))
    p,a,b,d=keeper_pose()
    solid_with(c,"Through_cable_keeper_ring",annulus(0.,0.,3.82,2.11,-1.13,1.38,56),case,
               lambda x,y,z:tuple(p+a*x+b*y+d*z))
    coat_rect(c,"Dark_mount_block_behind_cable_keeper",51.7,58.35,-53.08,-17.63,27.25,30.65,case,r=1.28,ed=0.)
    a,b=157.55,170.55;y=-160.98
    q=blank(rounded(y-5.22,y+5.22,1.08,5.21,1.76),flat(a),flat(b))
    solid_with(c,"External_power_connector_soft_shell",q,seal,lambda y,z,x:(x,y,z))
    q=blank(rounded(y-3.79,y+3.79,1.58,4.71,1.34),flat(169.53),flat(175.63))
    solid_with(c,"External_low_voltage_plug_plated_tip",q,metal,lambda y,z,x:(x,y,z))

def image_array():
    # An original raster painting: first light, layered hills, a misty waterline and sparse foreground reeds.
    H,W=1200,1920
    n=2048;rng=np.random.default_rng(440178)
    x=(np.arange(W,dtype=np.float32)[None,:]+.5)/W
    y=(np.arange(H,dtype=np.float32)[:,None]+.5)/H
    sm=lattice(rng,12,n)[:H,:W];fine=lattice(rng,312,n)[:H,:W]
    clouds=lattice(rng,41,n)[:H,:W];film=rng.normal(0.,.007,(H,W)).astype(np.float32)
    f=np.clip(y/.59,0.,1.)
    a=np.array((.33,.467,.551),dtype=np.float32)
    b=np.array((.847,.632,.426),dtype=np.float32)
    rgb=(a[None,None,:]*(1.-f[...,None])+b[None,None,:]*f[...,None])+(.034*sm+.015*film)[...,None]
    sx=.683;sy=.382
    d=np.sqrt(((x-sx)*1.62)**2+(y-sy)**2)
    glow=np.exp(-(d/.241)**2)
    rgb+=glow[...,None]*np.array((.138,.095,.038),dtype=np.float32)
    sun=np.clip((.045-d)/.0026+.5,0.,1.)*.96
    rgb=rgb*(1.-sun[...,None])+sun[...,None]*np.array((.993,.855,.552),dtype=np.float32)
    thin=np.exp(-((y-(.363+.026*np.sin(x*19.)+.018*sm))/.015)**2)*np.maximum(0.,.5+clouds)
    rgb=rgb*(1.-.20*thin[...,None])+.010*thin[...,None]
    roots=((.513,.033,2.65,.026,.06,.28),(.558,.043,2.19,.039,.17,.77),(.604,.066,2.44,.05,.32,-.25))
    for i,(datum,amp,freq,amp2,hill,phi) in enumerate(roots):
        shape=datum+amp*np.sin(math.tau*x*freq+phi)+amp2*np.sin(math.tau*x*(5.26-i*.23)+phi*.7)
        shape-=hill*.12*np.exp(-((x-(.17+i*.19))/.124)**2)
        slope=np.clip((y-shape-.0024*sm)/.0038+.5,0.,1.)
        haze=np.exp(-np.maximum(0.,y-shape)*12.)
        shade=np.array(((.341,.407,.440),(.272,.341,.353),(.183,.258,.251))[i],dtype=np.float32)
        sky=shade[None,None,:]+(.07*haze+.025*sm+.019*clouds)[...,None]
        rgb=rgb*(1.-slope[...,None])+slope[...,None]*sky
    water=np.clip((y-.654-.016*np.sin(x*5.7))/ .0038+.5,0.,1.)
    z=np.clip((y-.642)/.36,0.,1.)
    waves=.018*np.sin(1180.*y+25.*sm+2.*np.sin(x*73.+y*14.))+.031*clouds+.014*fine
    lightline=np.exp(-((x-sx-.031*np.sin(y*24.))/.124)**2)*(1.-.74*z)
    water_rgb=np.array((.179,.237,.229),dtype=np.float32)+(.071*(1.-z)+waves)[...,None]
    water_rgb+=lightline[...,None]*np.array((.258,.167,.079),dtype=np.float32)
    rgb=rgb*(1.-water[...,None])+water[...,None]*water_rgb
    bank=.807+.112*np.sin(2.66*x+.51)-.095*np.exp(-((x-.097)/.148)**2)+.013*sm
    mask=np.clip((y-bank)/.005+.5,0.,1.)
    fg=np.array((.099,.147,.119),dtype=np.float32)+(.042*clouds+.033*sm-.027*z)[...,None]
    rgb=rgb*(1.-mask[...,None])+mask[...,None]*fg
    for i in range(144):
        u=.006+(.48 if i<83 else .18)*rng.random()+(0. if i<83 else .79)
        row=.832+.03*rng.random();hh=.017+.135*rng.random()**2.4
        cols=int(u*W);rn=int(row*H);a0=max(0,cols-27);a1=min(W,cols+27)
        b0=max(0,rn-int(hh*H)-3);b1=min(H,rn+57)
        xx=x[:,a0:a1];yy=y[b0:b1]
        yy2=np.clip((row-yy)/hh,0.,1.)
        center=u+(.018*float(rng.normal()))*yy2**1.2
        mask=np.clip((.00145*(1.-.72*yy2)-np.abs(xx-center))/.0007+.4,0.,1.)*(yy<row+.014)*(yy>row-hh)
        bias=np.array((.074,.105,.081),dtype=np.float32)+float(rng.uniform(-.02,.023))
        rgb[b0:b1,a0:a1]=rgb[b0:b1,a0:a1]*(1.-mask[...,None])+bias[None,None,:]*mask[...,None]
    rgb+=film[...,None]
    return np.clip(rgb,0.,1.)

def make_materials(out):
    wood,b=mat("H044 nut-brown • oiled ash miters",.532,(.296,.169,.096))
    screen,bs=mat("H044 dynamic satin digital image",.308,(.277,.286,.279))
    n=2048;rng=np.random.default_rng(44173);a=np.arange(n,dtype=np.float32)/n
    x=a[None,:];y=a[:,None]
    sm=lattice(rng,30,n);fine=lattice(rng,237,n);wave=.58*np.sin(2.*math.pi*y*47.+2.3*sm)+.23*np.sin(2.*math.pi*y*145.)
    ribs=np.clip((wave+.27*sm-.36)*1.8,0.,1.)
    rgb=np.array((.642,.481,.332),dtype=np.float32)[None,None,:]+(.085*sm-.122*ribs+.017*fine)[...,None]
    rough=np.repeat((.465+.13*ribs+.08*fine)[...,None],3,axis=2)
    dy,dx=np.gradient(wave*.23+fine*.12)
    nrm=np.stack((-dx*.52,-dy*.7,np.ones_like(dy)),axis=2)
    nrm=nrm/np.sqrt(np.sum(nrm*nrm,axis=2,keepdims=True))*.5+.5
    with tempfile.TemporaryDirectory(prefix="h044_tex_",dir=out) as tmp:
        t=Path(tmp)
        for tag,img,s,k in (("BaseColor",rgb,True,"Base Color"),("Roughness",rough,False,"Roughness"),("Normal",nrm,False,"Normal")):
            f=t/(tag+".png");png(f,img)
            im=bpy.data.images.load(str(f),check_existing=False);im.name=PK+tag+" 2K"
            im.colorspace_settings.name="sRGB" if s else "Non-Color";im.pack()
            nt=wood.node_tree;i=nt.nodes.new("ShaderNodeTexImage");i.image=im
            if tag=="Normal":
                q=nt.nodes.new("ShaderNodeNormalMap");q.inputs["Strength"].default_value=.37
                nt.links.new(i.outputs["Color"],q.inputs["Color"]);nt.links.new(q.outputs["Normal"],b.inputs["Normal"])
            else:nt.links.new(i.outputs["Color"],b.inputs[k])
        f=t/"original_stillwater_artwork.png";png(f,image_array())
        im=bpy.data.images.load(str(f),check_existing=False);im.name=ART;im.colorspace_settings.name="sRGB";im.pack()
        nt=screen.node_tree;q=nt.nodes.new("ShaderNodeTexImage");q.image=im;q.extension="EXTEND"
        nt.links.new(q.outputs["Color"],bs.inputs["Base Color"]);nt.links.new(q.outputs["Color"],bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value=.93
    return (wood,mat("H044 straw taupe • fabric-look digital mat",.788,(.381,.303,.227))[0],
            mat("H044 smoke cocoa • molded rear cover",.519,(.103,.084,.067),.16)[0],
            mat("H044 warm aged brass • functional axes",.384,(.352,.255,.162),.62)[0],
            mat("H044 espresso graphite • pads and lead",.768,(.035,.032,.029))[0],screen,
            mat("H044 internal charcoal • screen carrier",.664,(.053,.042,.038))[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H044 Stillwater • digital photo display, folding easel and routed lead",sc.collection)
    c["references"]=list(REFS);c["display_sample"]="Synthetic raster painting created by this script, no outside photos."
    m=make_materials(a.out)
    housing(collection("01 • Mitred warm wood, matte surround and illuminated display",c),m)
    body(collection("02 • Separate rear panels, actual ventilation and power recess",c),m)
    kick(collection("03 • Editable metal hinge, easel and table feet",c),m)
    lead(collection("04 • Routed low voltage cable and separate end",c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT",
                             export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def ray(o,p,d,lim=55.):
    inv=o.matrix_world.inverted()
    ok,x,*_=o.ray_cast(inv@Vector(tuple(a/1000. for a in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*a for a in o.matrix_world@x) if ok else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    stats=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((f.calc_area() for f in bm.faces),default=0.)
            if bad or not o.data.uv_layers or vol<=0. or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            stats.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    b=vent_bounds()
    for p,q in zip(b,b[1:]):
        x=(p+q)/2.
        if ray(obs[BACKVENT],incl(x,145.64,-26.),(0.,C,S)) is not None:
            raise ValueError("rear vent blocked")
        if ray(obs[BACKVENT],incl(x+5.3,145.64,-26.),(0.,C,S)) is None:
            raise ValueError("rear vent between-cell web missing")
    if ray(obs[BACKPORT],incl(*PH,-27.),(0.,C,S)) is not None:
        raise ValueError("power inlet plane blocked")
    if ray(obs["Recessed_open_power_port_metal_bezel"],incl(*PH,-27.),(0.,C,S)) is not None:
        raise ValueError("power port bezel bore missing")
    d=obs[DISPLAY]
    p=ray(d,incl(0.,MZ,31.),(0,-C,-S))
    if p is None:raise ValueError("recuperated active panel absent")
    close(proj(p)[2],14.46,.045,"actual antiglare viewing plane")
    for x in (-100.,100.):
        pp=ray(d,incl(x,MZ,30.),(0,-C,-S))
        if pp is None:raise ValueError("incomplete screen near corners")
    for n,o in obs.items():
        if n.endswith("_table_contact") or n=="Rear_easel_rubber_contact_at_table":
            z=1000.*min((o.matrix_world@v.co).z for v in o.data.vertices)
            close(z,0.,.03,"positive front and back stand foot contact")
    clip=obs["Through_cable_keeper_ring"]
    p,a,b,d=keeper_pose()
    k=p+d*8.
    if ray(clip,tuple(k),tuple(-d)) is not None or ray(clip,tuple(k+2.77*a),tuple(-d)) is None:
        raise ValueError("separate through cable guide required")
    return {"format":label,"passed":True,"parts":stats,"real_rear_vent_slots":16,"front_screen_hw_mm":[215.32,134.64],
            "standing_nominal_contact":[0.,0.,0.],"display_light_plane_mm":14.46,"screen_art":"Original computer-generated image"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        i=[x for x in bpy.data.images if x.name.startswith(PK)]
        art=bpy.data.images.get(ART)
        if len(i)!=3 or any(not x.packed_file or tuple(x.size)!=(2048,2048) for x in i) or not art or not art.packed_file or tuple(art.size)!=(1920,1200):
            raise ValueError("native veneer and original display image not fully packed")
        d["native_packed_texture_and_display_count"]=len(i)+1
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        im=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(im)<4 or any("bufferView" not in i for i in im) or not any("emissiveTexture" in m for m in q.get("materials",[])):
            raise ValueError("GLB packed display lighting or geometry missing")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("exported mesh UV missing")
        d["glb_embedded_images"]=len(im)
    print("H044 QA "+json.dumps(d),flush=True)

def stage(sc,view):
    c=collection("Photo only • restrained tabletop and plaster",sc.collection)
    f,_=mat("Photo only • desaturated slate table",.85,(.151,.168,.163))
    b,_=mat("Photo only • dark charcoal-plum wall",.864,(.096,.094,.126))
    coat_rect(c,"Photo tabletop",-610.,610.,-512.,570.,-34.,-.35,f,r=8.5,ed=0.)
    ya,yb=(-312.,-286.) if view not in ("rear","port") else (286.,312.)
    coat_rect(c,"Photo shallow smooth wall",-737.,737.,ya,yb,-.3,589.,b,r=7.2,ed=0.)
    if view=="installed":
        d,_=mat("Photo only • desaturated wall book spines",.815,(.144,.116,.095))
        for i in range(3):
            x=-203.+i*13.6
            coat_rect(c,"Photo indistinct upright book edge",x-6.5,x+6.5,-117.,-36.,-.3,131.-12.7*i,d,r=2.3,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="sleep":
        dark,_=mat("Photo only • muted inactive satin panel",.366,(.028,.027,.031),.08)
        o=sc.objects[DISPLAY];o.data.materials.clear();o.data.materials.append(dark)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.77);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.11
    sc.world=bpy.data.worlds.new("Photo only • modest slate gray room ambience");sc.world.use_nodes=True
    g=sc.world.node_tree.nodes["Background"]
    g.inputs["Color"].default_value=(.519,.559,.583,1.);g.inputs["Strength"].default_value=.32
    for label,p,e,w,h,col,look in (
        ("warm ash frame raking key",(-.219,.212,.295),7.7,.168,.212,(1.,.884,.731),(-.014,.01,.079)),
        ("cool soft matte fill",(.228,.135,.222),4.2,.148,.160,(.848,.924,1.),(.063,-.014,.101)),
        ("rear vent sidelight",(.177,-.141,.245),7.7,.114,.149,(1.,.914,.793),(.028,-.032,.08)),
        ("rear cable-glint",(-.167,-.089,.161),4.1,.106,.148,(.9,.952,1.),(.041,-.058,.061))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object
        l.name="Photo only • "+label;l.data.energy=e;l.data.shape="RECTANGLE";l.data.size=w;l.data.size_y=h
        l.data.color=col;aim(l,look)
    if a.view=="hero":pos,look,zoom=(.104,.402,.205),(.007,-.032,.085),.330
    elif a.view=="rear":pos,look,zoom=(.140,-.383,.227),(.026,-.056,.085),.380
    elif a.view=="port":pos,look,zoom=(.133,-.222,.112),(.057,-.050,.048),.142
    elif a.view=="detail":pos,look,zoom=(-.137,.212,.194),(-.083,-.022,.119),.139
    elif a.view=="sleep":pos,look,zoom=(.107,.358,.176),(0.,-.025,.084),.318
    else:pos,look,zoom=(.064,.463,.215),(-.017,-.023,.090),.446
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.00065;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
