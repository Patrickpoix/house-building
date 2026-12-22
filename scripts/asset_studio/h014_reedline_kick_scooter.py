"""H014 • Reedline, children's three-wheel push scooter, closed scale prop.

First-party geometry/scale cues, not product copies:
https://www.globber.com/us/product/primo-foldable/
https://microkickboard.com/collections/micro-mini/products/mini-led-scooter
Original warm quartz/copper-sage shell, concave swappable torsion grip tile,
separate carriages, nested stem, and curved rear fender with cap shoe.
No claims about child safety, load, locking, stopping or roadworthiness.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,mat,solid
from h002_boot_jack import blank,close,flat,ray,rounded
from h003_mailbox import coat_rect,bearing
from h004_house_number import annulus,circle
from h005_raincoat_valet import sweep
from h009_city_stroller import cyl_x,pipe,tire,ring_rim,wheel_spokes

ID="H014"
REFS=("https://www.globber.com/us/product/primo-foldable/",
      "https://microkickboard.com/collections/micro-mini/products/mini-led-scooter")
FRONT=(-225.,60.,60.,29.)
REAR=(246.,48.,48.,32.)
FOLD=(0.,-153.,126.)
BRAKE=(0.,185.,78.)
FA=-83.
BA=-5.0
SLIDE=-173.
GRIP_LIM=154.
UPPER=("Inner_telescopic_tube","Stem_top_taper","Crossbar_T","T_lower_joint",
       "L_ribbed_grip","R_ribbed_grip","L_grip_cap","R_grip_cap",
       "Height_reference_marks","Spring_height_detent")
LOWER=("Forked_hinge_yoke","Outer_extruded_stem","Protective_end_boot",
       "Split_height_collar","Collar_boss","Cam_lip_lever","Cam_axle",
       "Fold_hinge_moving_pin_tip_L","Fold_hinge_moving_pin_tip_R")
BRAKES=("Freestanding_rear_fender","Rear_brake_tread_pad","Rear_brake_tread_ridges",
        "Brake_cheek_L","Brake_cheek_R")

def sy(z):return -153.+.095*(z-126.)

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","folded","detail","rear"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected actual project")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def part(c,n,vfu,m,edge=0.):
    ob=solid(n,*vfu,m,c,(0.,0.))
    if edge:finish_edges(ob,edge,.48)
    return ob

def shaped(c,n,xy,z0,z1,m,edge=0.):
    return part(c,n,blank(xy,z0,z1),m,edge)

def yz(c,n,points,x0,x1,m,edge=0.):
    v,f,u=blank(points,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,edge)

def parse_width(x,y):
    # Shallow footbed trough leaves visible tapered margins.
    return 61.5+1.85*(abs(x)/61.)**2+.8*((y-8.)/190.)**2

def deck_shape(w,y0,y1,r):
    shape=[]
    for x,y in rounded(-w,w,y0,y1,r):
        t=(y-y0)/(y1-y0)
        q=.74+.29*math.sin(math.pi*(.12+.80*t))
        shape.append((q*x,y))
    return shape

def plank(c,n,m,levels):
    rings=[[(x,y,z(x,y)) for x,y in deck_shape(w,y0,y1,r)] for w,y0,y1,r,z in levels]
    return sweep(n,rings,c,m,False)

def deck_insert(c,m):
    # Top/bottom are tessellated concentric closed surfaces, not a non-planar ngon.
    ring=deck_shape(58.,-139.,164.,24.)
    n=len(ring);levels=12;cy=12.5
    v=[];faces=[];uv=[]
    for lift in (-.90,0.):
        for i in range(1,levels+1):
            t=i/levels
            for px,py in ring:
                x=px*t;y=cy+t*(py-cy)
                v.append((x,y,parse_width(x,y)+lift))
        v.append((0.,cy,parse_width(0.,cy)+lift))
    k=n*levels+1
    for d in (0,k):
        for i in range(n):
            j=(i+1)%n
            faces.append((d+n*levels,d+i,d+j))
        for l in range(levels-1):
            b=d+l*n
            for i in range(n):
                j=(i+1)%n
                faces.append((b+i,b+j,b+j+n,b+i+n))
    for f in faces:
        uv.append([(.5+v[i][0]/130.,.5+v[i][1]/330.) for i in f])
    b=(levels-1)*n
    for i in range(n):
        j=(i+1)%n
        faces.append((b+i,b+j,b+j+k,b+i+k))
        uv.append([(i/n,0.),((i+1)/n,0.),((i+1)/n,.01),(i/n,.01)])
    return part(c,"Shallow_contoured_inset_grip_deck",(v,faces,uv),m,.20)

def groove_treads(c,n,m):
    v=[];f=[];u=[]
    for i in range(18):
        y=-104.+15.1*i
        for s in (-1,1):
            xy=[]
            for x,yadd in rounded(3.8,48.5,-1.7,1.7,1.18):
                xy.append((s*x,y+yadd-.18*(x-3.8)+.00114*(x-3.8)**2))
            v0,f0,u0=blank(xy,lambda x,y:parse_width(x,y)-.14,
                               lambda x,y:parse_width(x,y)+.99)
            k=len(v);v+=v0;f.extend(tuple(j+k for j in face) for face in f0);u+=u0
    return part(c,n,(v,f,u),m,.20)

def orth_stem(c,n,z0,z1,r,material,inner=None):
    """Separate round-core nested metal pieces; open outer tube has a genuine bore."""
    if inner is None:v,f,u=blank(circle(0,0,r,56),flat(z0),flat(z1))
    else:v,f,u=annulus(0,0,r,inner,z0,z1,56)
    ob=part(c,n,([(x,y+sy(z),z) for x,y,z in v],f,u),material,.28)
    for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
    return ob

def grip(c,n,s,material):
    rings=[]
    for i in range(89):
        b=68.5+i*.951
        if b<73.:rr=14.1+2.4*(73.-b)/4.5
        elif b>145.:rr=14.4+1.45*min((b-145.)/4.3,1.)
        else:rr=13.85+.70*(.5+.5*math.cos(math.tau*(b-73.)/4.30))**3
        rings.append([(s*b,sy(730.)+rr*math.cos(math.tau*j/52),
                       730.+rr*math.sin(math.tau*j/52)) for j in range(52)])
    return sweep(n,rings,c,material,True)

def axle_end(c,n,x,sg,y,z,metal,boss):
    a,b=sorted((x+sg*13.4,x+sg*17.25))
    cyl_x(c,n+"_dust_dome",a,b,y,z,12.4,boss,.61)
    a,b=sorted((x+sg*17.0,x+sg*18.65))
    cyl_x(c,n+"_bearing_button",a,b,y,z,7.3,metal,.40)

def carve_guard(c,m):
    # An open, sealed curved sheet around the rear tread, not a filled cylinder.
    y,z,r,_=REAR
    rows=[]
    for i in range(57):
        t=math.radians(162.-121.*i/56.)
        width=19.4+3.1*math.sin(math.pi*i/56.)
        rows.append((t,width))
    verts=[];faces=[]
    for shift in (0,3.5):
        for t,w in rows:
            for i in range(13):
                q=i/6.-1.
                rr=r+5.40+shift-1.12*abs(q)**2
                verts.append((q*w,y+rr*math.cos(t),z+rr*math.sin(t)))
    n=13;k=len(rows)*n
    for side in (0,k):
        for j in range(len(rows)-1):
            for i in range(n-1):
                a=side+j*n+i
                faces.append((a,a+1,a+n+1,a+n))
    for j in (0,len(rows)-1):
        for i in range(n-1):
            a=j*n+i
            faces.append((a,a+1,a+k+1,a+k))
    for i in (0,n-1):
        for j in range(len(rows)-1):
            a=j*n+i
            faces.append((a,a+n,a+n+k,a+k))
    uv=[[(.5+verts[j][0]/100,(j%k//n)/56.) for j in face] for face in faces]
    ob=part(c,BRAKES[0],(verts,faces,uv),m)
    for p in ob.data.polygons:p.use_smooth=True
    return ob

def band_z(x,y):
    return REAR[1]+math.sqrt((REAR[2]+8.80-.95*(x/22.)**2)**2-(y-REAR[0])**2)

def marker(c,m):
    v=[];f=[];u=[]
    for z,w in ((557.,5.4),(581.,4.4),(605.,4.4),(629.,5.4)):
        yz0=[(sy(z)-11.90,z-.7),(sy(z)-12.51,z-.7),(sy(z)-12.51,z+.7),(sy(z)-11.90,z+.7)]
        v1,f1,u1=blank(yz0,flat(-w),flat(w));k=len(v)
        v.extend((d,y,z) for y,z,d in v1);f.extend(tuple(i+k for i in ff) for ff in f1);u+=u1
    return part(c,"Height_reference_marks",(v,f,u),m)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True)
    ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H014 Reedline • children's push scooter",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original prop with two front wheels, low standing deck, stem slide-and-fold display and rear foot fender. Geometry only; no safety, applied load or stopping tests."
    under=collection("01 Deck, triple wheel carriage and two-point fork",c)
    stem=collection("02 Steering stem, fold hinge and grip",c)
    brake=collection("03 Foot fender and bracket",c)
    deep,_=mat("Eucalyptus oxide • satin structural powder coat",.421,(.132,.250,.224),.24)
    light,_=mat("Weathered mineral sage • molded aero shield",.50,(.269,.368,.307),.10)
    foam,_=mat("Smoked walnut • moulded standing-grip insert",.698,(.150,.114,.089))
    tile,_=mat("Rib tops • muted tobacco cork tone",.703,(.242,.175,.124))
    rubber,_=mat("Graphite violet • cast polyurethane tread",.609,(.075,.064,.073))
    clay,_=mat("Dried ochre • soft grip elastomer",.673,(.377,.231,.150))
    pal,_=mat("Oat bronze anodizing • wheel core and pivots",.401,(.446,.357,.249),.52)
    steel,_=mat("Fine gray • brushed 6061 and steel",.343,(.329,.336,.316),.67)
    plank(under,"Moulded_deck_shell",deep,[(58.,-155.,172.,26.,flat(32.)),
           (68.,-165.,181.,28.,flat(37.)),(70.,-168.,186.,29.,flat(52.)),
           (68.,-166.,183.,28.,flat(60.)),(65.,-164.,180.,27.,lambda x,y:parse_width(x,y)-.70)])
    deck_insert(under,foam)
    groove_treads(under,"Paired_moulded_traction_herringbones",tile)
    for x,side in ((-36.,"L"),(36.,"R")):
        coat_rect(under,side+"_closed_bottom_extrusion_web",x-6,x+6,-121,156,26.5,34.5,
                  deep,r=4.8,ed=.74)
    coat_rect(under,"Front_lean_carriage_shield",-74,74,-254,-131,51,75,light,r=24.,ed=2.25)
    coat_rect(under,"Lower_carriage_block",-62,62,-244,-159,29,58,deep,r=16.,ed=1.29)
    coat_rect(under,"Rear_deck_spine",-32,32,139,196,32,59,deep,r=11.7,ed=1.29)
    for x,side,sg in ((-106.,"L",-1.),(106.,"R",1.)):
        y,z,r,depth=FRONT
        tire(under,side+"_front_poly_tyre",x,y,z,r,depth,rubber)
        ring_rim(under,side+"_front_precision_rim",x,y,z,r,depth,light)
        wheel_spokes(under,side+"_front_cast_spokes",x,y,z,r,depth,pal)
        cyl_x(under,side+"_front_hub",x-13.8,x+13.8,y,z,12.4,deep,.85)
        axle_end(under,side+"_front",x,sg,y,z,steel,pal)
        yy=[(sg*40.,-207.,49.),(sg*56.,-215.,45.),(sg*74.,-224.,50.),(sg*87.,-225.,60.)]
        pipe(under,side+"_pivot_arm",yy,9.4,deep,True,(0,1,0))
        a,b=sorted((sg*78.,sg*106.))
        cyl_x(under,side+"_stub_axle",a,b,y,z,5.2,steel,.44)
        a,b=sorted((sg*79.,sg*90.))
        cyl_x(under,side+"_inboard_hub_spacer",a,b,y,z,9.8,pal,.51)
        a,b=sorted((sg*51.,sg*60.))
        bearing(under,side+"_low_pivot_bush",a,b,-207.,49.,10.9,6.4,steel)
        shaped(under,side+"_toe_guide",
               [(sg*x,y) for x,y in [(36.,-232.),(50.,-246.),(66.,-241.),(65.,-212.),(47.,-203.)]],
               flat(73.),flat(78.),light,.82)
    y,z,r,depth=REAR
    tire(under,"Rear_poly_tyre",0.,y,z,r,depth,rubber)
    ring_rim(under,"Rear_precision_rim",0.,y,z,r,depth,light)
    wheel_spokes(under,"Rear_cast_spokes",0.,y,z,r,depth,pal)
    cyl_x(under,"Rear_hub",-14.1,14.1,y,z,10.8,deep,.83)
    cyl_x(under,"Rear_live_axle",-27.,27.,y,z,4.6,steel,.44)
    for sg,side in ((-1.,"L"),(1.,"R")):
        a,b=sorted((22.*sg,28.*sg))
        yz(under,"Rear_fork_"+side,[(154,38),(163,59),(194,56),(246,61),(260,53),(261,39),(246,34),(191,29)],
           a,b,deep,1.0)
        a,b=sorted((27.2*sg,30.1*sg))
        cyl_x(under,"Rear_nut_"+side,a,b,y,z,8.5,pal,.54)
    y,z=BRAKE[1:]
    cyl_x(brake,"Brake_hinge_axle",-22.,22.,y,z,4.7,steel,.44)
    for sg,side in ((-1.,"L"),(1.,"R")):
        a,b=sorted((18*sg,22.4*sg))
        yz(brake,"Brake_cheek_"+side,[(y-4,z-6),(y-6,z+5),(207.,z+14),(226.,z+25),
                                     (230.,z+22),(214.,z+10),(188.,z-5)],
           a,b,deep,.46)
    carve_guard(brake,light)
    shaped(brake,BRAKES[1],rounded(-16.,16.,226.,266.,7.1),
           lambda x,y:band_z(x,y)-.28,lambda x,y:band_z(x,y)+1.9,foam,.52)
    vv=[];ff=[];uu=[]
    for y in (232.,238.,244.,250.,256.,262.):
        v,f,u=blank(rounded(-12.3,12.3,y-.73,y+.73,.49),
                    lambda x,y:band_z(x,y)+1.74,lambda x,y:band_z(x,y)+2.78)
        k=len(vv);vv+=v;ff.extend(tuple(j+k for j in face) for face in f);uu+=u
    part(brake,BRAKES[2],(vv,ff,uu),tile,.13)
    coat_rect(under,"Fold_hinge_socket",-27.,27.,-182.,-120.,69.,110.,deep,r=11.3,ed=1.14)
    for sg,side in ((-1.,"L"),(1.,"R")):
        a,b=sorted((16.*sg,26.*sg))
        yz(under,"Fold_hinge_fixed_ear_"+side,[(-174,89),(-173,126),(-166,140),(-153,146),
                (-138,142),(-131,130),(-130,88)],a,b,deep,.91)
        a,b=sorted((24.*sg,27.*sg))
        bearing(under,"Fold_pivot_trim_"+side,a,b,FOLD[1],FOLD[2],13.5,6.2,pal)
        a,b=sorted((26.5*sg,28.4*sg))
        cyl_x(stem,"Fold_hinge_moving_pin_tip_"+side,a,b,FOLD[1],FOLD[2],6.1,steel,.28)
    cyl_x(under,"Fixed_folding_pin",-26.,26.,FOLD[1],FOLD[2],5.8,steel,.39)
    yz(stem,"Forked_hinge_yoke",[(-172,124),(-168,134),(-159,144),(-151,160),
        (-136,159),(-132,137),(-137,120),(-151,112),(-163,116)],-15.5,15.5,deep,.75)
    orth_stem(stem,"Outer_extruded_stem",148.,511.,17.4,deep,13.3)
    orth_stem(stem,"Protective_end_boot",150.,184.,19.0,rubber,16.1)
    orth_stem(stem,"Split_height_collar",496.,523.,21.1,light,12.9)
    coat_rect(stem,"Collar_boss",10.5,29.7,sy(509.)-8.4,sy(509.)+10.4,500.,523.,light,r=4.3,ed=.86)
    cyl_x(stem,"Cam_axle",24.,34.5,sy(510.),511.,4.7,pal,.45)
    yz(stem,"Cam_lip_lever",[(sy(510.)-5.5,506.),(sy(510.)+5.8,506.),(sy(510.)+11.9,512.),
         (sy(510.)+15.0,524.),(sy(510.)+17.5,530.),(sy(510.)+13.2,534.),
         (sy(510.)+7.0,531.),(sy(510.)+4.8,522.),(sy(510.)-5.0,516.)],28.8,34.9,deep,.58)
    orth_stem(stem,"Inner_telescopic_tube",445.,730.,12.55,steel,8.8)
    orth_stem(stem,"Stem_top_taper",710.,732.,14.0,deep,12.3)
    orth_stem(stem,"T_lower_joint",720.,743.,15.2,deep)
    cyl_x(stem,"Crossbar_T",-145.2,145.2,sy(730.),730.,10.6,deep,.65)
    marker(stem,pal)
    # Top grip ends are independent caps; non-text scale ticks and detent.
    v,f,u=blank(circle(0,0,3.1,32),flat(617.),flat(621.8))
    part(stem,"Spring_height_detent",([(x,y+sy(z)-11.,z) for x,y,z in v],f,u),pal,.26)
    for sg,side in ((-1.,"L"),(1.,"R")):
        grip(stem,side+"_ribbed_grip",sg,clay)
        a,b=sorted((151.3*sg,GRIP_LIM*sg))
        cyl_x(stem,side+"_grip_cap",a,b,sy(730.),730.,15.1,deep,.64)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",
                             export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def rotor(point,a):
    p=Vector(point)*.001
    return Matrix.Translation(p)@Matrix.Rotation(math.radians(a),4,"X")@Matrix.Translation(-p)

def fold():
    r=rotor(FOLD,FA);tr=Matrix.Translation(Vector((0,.095*SLIDE,SLIDE))*.001)
    for n in LOWER+UPPER:
        o=bpy.context.scene.objects[n];o.matrix_world=r@(tr if n in UPPER else Matrix.Identity(4))@o.matrix_world
    bpy.context.view_layer.update()

def press():
    r=rotor(BRAKE,BA)
    for n in BRAKES:
        o=bpy.context.scene.objects[n];o.matrix_world=r@o.matrix_world
    bpy.context.view_layer.update()

def vbound(o,i,fn):
    return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def verify(fmt):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} meshes, expected {EXPECTED}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            seams=sum(not e.is_manifold for e in bm.edges)
            if seams and fmt=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            bad=sum(not e.is_manifold for e in bm.edges)
            volume=bm.calc_volume(signed=True)
            if bad or volume<=0 or not o.data.uv_layers or any(f.calc_area()<1e-14 for f in bm.faces):
                raise ValueError(f"{n} invalid topology: {bad}, {volume}")
            rows.append((n,seams,bad,round(volume,11)))
        finally:bm.free()
    for n,x,y,z,r in (("L_front_poly_tyre",-106.,*FRONT[:3]),
                      ("R_front_poly_tyre",106.,*FRONT[:3]),("Rear_poly_tyre",0.,*REAR[:3])):
        wheel=obs[n]
        close(ray(wheel,(x,y,-15.),(0,0,1)).z,0.,.09,"three independent rolling contacts")
        close(ray(wheel,(x,y,2*r+31.),(0,0,-1)).z,2*r,.09,"nominal wheel diameters")
    foot=obs["Shallow_contoured_inset_grip_deck"]
    foot_rows=[]
    for x in (-42.,0.,42.):
        for y in (-107.,5.,137.):
            zz=ray(foot,(x,y,88.),(0,0,-1)).z
            close(zz,parse_width(x,y),.57,"clear standing deck samples")
            foot_rows.append(round(zz,3))
    # Independent hollow outer parts and genuine sleeve overlap in riding mode.
    outer=obs["Outer_extruded_stem"];inner=obs[UPPER[0]]
    at=ray(outer,(0,sy(403.),403.),(1,0,0))
    close(at.x,13.3,.16,"outer sleeve actual bore")
    close(ray(inner,(41.,sy(474.),474.),(-1,0,0)).x,12.55,.18,"nested inner tube")
    close(min(vbound(outer,2,max),vbound(inner,2,max))-max(vbound(outer,2,min),vbound(inner,2,min)),
          66.,.18,"running sleeve overlap")
    f=obs[BRAKES[0]]
    z0=ray(f,(0,246.,100.),(0,0,1)).z
    close(z0,101.4,.2,"real brake radial running gap")
    abc={n:obs[n].matrix_world.copy() for n in LOWER+UPPER+BRAKES}
    try:
        press()
        z1=ray(f,(0,246.,89.),(0,0,1)).z
        if not 95.2<z1<100.:raise ValueError(f"brake fender did not sweep toward wheel: {z1}")
        fold()
        folded_ceiling=max(vbound(obs[n],2,max) for n in UPPER+LOWER)
        folded_floor=min(vbound(obs[n],2,min) for n in UPPER+LOWER if n not in ("Forked_hinge_yoke",))
        if not (folded_ceiling<201. and folded_floor>106.):
            raise ValueError(f"fold clear envelope failed {folded_floor}/{folded_ceiling}")
        for y in (20.,115.,186.):
            # Under folded steering column, deck surface/foot zone remains below it.
            if ray(foot,(0.,min(y,150.),94.),(0,0,-1)).z>66.:
                raise ValueError("deck outside nominal folded lower zone")
    finally:
        for n,m in abc.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    lo=[min(vbound(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(vbound(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":fmt,"passed":True,"bounds_mm":[lo,hi],"independent_meshes":len(obs),"parts":rows,
            "wheel_diameter_mm":[120.,120.,96.],"standing_deck_heights_mm":foot_rows,
            "closed_gap_mm":round(z0-96.,3),"pressed_model_gap_mm":round(z1-96.,3),
            "folded_stem_height_mm":round(folded_ceiling,3),
            "scope":"Visual geometry only; no brake effectiveness, child safety or load testing"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as t:
            sig,v,n=struct.unpack("<4sII",t.read(12));k,tag=struct.unpack("<I4s",t.read(8))
            if sig!=b"glTF" or v!=2 or n!=f.stat().st_size or tag!=b"JSON":raise ValueError("GLB header")
            q=json.loads(t.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=8:
            raise ValueError("Independent geometry and eight PBR materials expected")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("Missing UV")
        d["pbr_materials"]=len(q["materials"])
    print("H014 QA "+json.dumps(d),flush=True)

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a)
    sc=bpy.context.scene
    if a.view=="folded":fold()
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pref=bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type="OPTIX";pref.refresh_devices()
        if not any(d.type=="OPTIX" for d in pref.devices):raise RuntimeError("OptiX unavailable")
        for d in pref.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.8);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.20
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    m,_=mat("Photo only • warm gray linoleum",.82,(.325,.299,.257))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Photo only • soft ambient sky");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.465,.498,.541,1.)
    b.inputs["Strength"].default_value=.42
    for pos,power,sz,col in (((-1.12,-1.00,1.92),236.,1.32,(1.,.938,.854)),
                              ((.93,.98,1.48),248.,1.46,(1.,.974,.910)),
                              ((1.13,-1.17,.65),107.,1.12,(.911,.946,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0,0,.27))
    if a.view=="hero":pos,focus,scale=(1.26,-1.41,1.18),(0,-.041,.374),1.01
    elif a.view=="folded":pos,focus,scale=(1.21,-.79,.87),(0,.006,.088),.80
    elif a.view=="rear":pos,focus,scale=(.662,1.05,.658),(0,.193,.112),.487
    else:pos,focus,scale=(.82,-1.09,.58),(0,-.167,.147),.448
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

EXPECTED=70

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
