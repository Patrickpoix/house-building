"""H009 • Aster city stroller, display asset in the unfolded, unoccupied pose.
Reference photos/architecture only:
https://nunababy.eu/uk/trvl-compact-travel-pushchair
https://www.bugaboo.com/gb-en/pushchairs/bugaboo-butterfly/bugaboo-butterfly-travel-pram-PM005033.html
Original rust-sage / flax geometry. This asset is not a working child carriage,
folding mechanism, restraint, or design validated for fabrication or child use.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bpy
import bmesh
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim, collection, finish_edges, lattice, mat, png, solid
from h002_boot_jack import bezier, blank, close, flat, ray, rounded
from h003_mailbox import coat_rect, faceplate
from h004_house_number import circle
from h005_raincoat_valet import sweep

ID="H009"
REFS=("https://nunababy.eu/uk/trvl-compact-travel-pushchair",
      "https://www.bugaboo.com/gb-en/pushchairs/bugaboo-butterfly/bugaboo-butterfly-travel-pram-PM005033.html")
REAR=(213.,-295.,95.)
FRONT=(185.,221.,74.)
EXPECTED=67

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","back","wheel"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320-3000, samples 4-256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("actual project checkout required")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain within local Studio folder")
    return a

def part(c,n,g,m,e=0.):
    o=solid(n,*g,m,c,(0.,0.))
    if e:finish_edges(o,e,.47)
    return o

def cyl_x(c,n,x0,x1,y,z,r,m,e=0.):
    v,f,u=blank(circle(y,z,r,56),flat(x0),flat(x1))
    return part(c,n,([(d,a,b) for a,b,d in v],f,u),m,e)

def catm(points):
    result=[]
    for i in range(len(points)-1):
        p=[Vector(points[max(i-1,0)]),Vector(points[i]),Vector(points[i+1]),Vector(points[min(i+2,len(points)-1)])]
        n=max(7,round((p[2]-p[1]).length/8.))
        for j in range(n):
            t=j/n
            result.append(tuple(.5*(2*p[1]+(-p[0]+p[2])*t+
                         (2*p[0]-5*p[1]+4*p[2]-p[3])*t*t+
                         (-p[0]+3*p[1]-3*p[2]+p[3])*t*t*t)))
    return result+[tuple(points[-1])]

def pipe(c,n,points,r,m,interpolate=True,reference=(1,0,0)):
    path=catm(points) if interpolate else points
    section=[]
    for i,p in enumerate(path):
        direction=(Vector(path[min(i+1,len(path)-1)])-Vector(path[max(0,i-1)])).normalized()
        normal=Vector(reference);normal=(normal-direction*direction.dot(normal)).normalized()
        third=direction.cross(normal).normalized()
        if normal.length<.95 or third.length<.95:raise ValueError(f"{n}: unsuitable sweep basis")
        section.append([tuple(Vector(p)+r*(normal*math.cos(math.tau*j/24)+third*math.sin(math.tau*j/24))) for j in range(24)])
    return sweep(n,section,c,m)

def panel_grid(c,n,grid,th,m,kind="xy"):
    # Real inner/outer cloth/seat skins close along the entire border.
    ny=len(grid);nx=len(grid[0]);count=ny*nx
    v=[val for row in grid for val in row]
    for j,row in enumerate(grid):
        for i,p in enumerate(row):
            u=(Vector(grid[j][min(i+1,nx-1)])-Vector(grid[j][max(i-1,0)])).normalized()
            w=(Vector(grid[min(j+1,ny-1)][i])-Vector(grid[max(j-1,0)][i])).normalized()
            normal=u.cross(w).normalized()
            if normal.z<0.:normal=-normal
            if kind=="hood":normal=(Vector((p[0]*.002,-.32 if j<ny//3 else .26,1.))).normalized()
            v.append(tuple(Vector(p)-th*normal))
    faces=[]
    for layer in (0,count):
        for j in range(ny-1):
            for i in range(nx-1):
                k=layer+j*nx+i;faces.append((k,k+1,k+nx+1,k+nx))
    for row in (0,ny-1):
        for i in range(nx-1):
            k=row*nx+i;faces.append((k,k+1,k+1+count,k+count))
    for i in (0,nx-1):
        for j in range(ny-1):
            k=j*nx+i;faces.append((k,k+nx,k+nx+count,k+count))
    arc=[0.]
    for a,b in zip(grid[:-1],grid[1:]):arc.append(arc[-1]+math.dist(a[nx//2],b[nx//2]))
    def coords(k):
        j,i=divmod(k%count,nx);x=grid[j][i][0]
        return (.5+x/490.,arc[j]/490.)
    ob=part(c,n,(v,faces,[[coords(k) for k in f] for f in faces]),m)
    for f in ob.data.polygons:f.use_smooth=True
    return ob

def seat_grid():
    # Raised sides and a slightly concave seat-back width curve.
    path=bezier((-235.,767.),(-190.,711.),(-158.,569.),(-99.,492.),23)
    path+=bezier((-99.,492.),(-64.,472.),(32.,477.),(118.,480.),23)[1:]
    path+=bezier((118.,480.),(143.,480.),(153.,468.),(165.,456.),10)[1:]
    rows=[]
    for y,z in path:
        u=(y+235.)/400.
        width=139.+20.*math.sin(math.pi*.83*u)
        w=max(0,1.-abs(y+145.)/90.)
        rows.append([(width*k/12,y+5.*(abs(k/12)**2)*w,z+22.*(abs(k/12)**3)*(1.-.72*u)) for k in range(-12,13)])
    return rows

def hood_grid():
    # Tension envelope of a three-hoop hood over the seat. Lower seams follow
    # the shorter path to the pivot; center panels follow the full bow length.
    path=bezier((-251.,717.),(-270.,850.),(-219.,947.),(-89.,953.),24)
    path+=bezier((-89.,953.),(5.,950.),(84.,921.),(121.,859.),22)[1:]
    rows=[]
    for i,(y,z) in enumerate(path):
        t=i/(len(path)-1)
        width=155.+39.*math.sin(.85*math.pi*t)+12.*t
        r=1.0+11.*math.sin(math.pi*t)
        row=[]
        for k in range(-16,17):
            h=k/16;e=abs(h)**2.15
            row.append((width*h,y-(46.+40.*t)*e,z-(r+119.*t**.61)*e))
        rows.append(row)
    return rows

def paint_fabric(out):
    """Packed 2K woven face maps; linked gray data and tangent-space normal."""
    material,bs=mat("Woven oat • canopy and cushion",.67,(.474,.365,.248))
    n=2048
    time=np.arange(n,dtype=np.float32)/n
    x,y=time[None,:],time[:,None]
    noise=lattice(np.random.default_rng(13029),141,n)
    fx=(.5+.5*np.sin(2*np.pi*249*x))**2
    fy=(.5+.5*np.sin(2*np.pi*241*y))**2
    warp=(.5+.5*np.sin(2*np.pi*(120*y+126*x)))
    weave=fx*(.52+.45*warp)+fy*(.56+.42*(1-warp))
    tint=np.array((.66,.579,.446),np.float32)
    col=tint*(1+.037*noise+.041*(weave-.5))[...,None]
    h=.17*weave+.035*noise
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.35
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.35
    size=np.sqrt(1+dx*dx+dy*dy)
    normal=np.stack((.5-.5*dx/size,.5+.5*dy/size,.5+.5/size),axis=-1)
    rough=.68+.032*noise+.045*(weave-.5)
    nt=material.node_tree
    nodes={}
    with tempfile.TemporaryDirectory(prefix="_h009",dir=out) as tmp:
        for key,arr in (("BaseColor",col),("Roughness",np.broadcast_to(rough[...,None],normal.shape)),("Normal",normal)):
            p=Path(tmp)/("H009_Fabric_"+key+".png")
            png(p,arr)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H009 Fabric "+key
            if key!="BaseColor":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            node=nt.nodes.new("ShaderNodeTexImage");node.image=im;nodes[key]=node
    sep=nt.nodes.new("ShaderNodeSeparateColor")
    nm=nt.nodes.new("ShaderNodeNormalMap");nm.uv_map="UVMap"
    nt.links.new(nodes["BaseColor"].outputs["Color"],bs.inputs["Base Color"])
    nt.links.new(nodes["Roughness"].outputs["Color"],sep.inputs["Color"]);nt.links.new(sep.outputs["Green"],bs.inputs["Roughness"])
    nt.links.new(nodes["Normal"].outputs["Color"],nm.inputs["Color"]);nt.links.new(nm.outputs["Normal"],bs.inputs["Normal"])
    return material

def tire(c,n,x,y,z,r,depth,m):
    ns=128
    rings=[(-depth*.45,.81*r),(-depth*.50,.86*r),(-depth*.43,.94*r),
           (-depth*.32,.975*r),(-depth*.13,1.*r),(depth*.13,1.*r),
           (depth*.32,.975*r),(depth*.43,.94*r),(depth*.50,.86*r),(depth*.45,.81*r),
           (depth*.26,.785*r),(-depth*.26,.785*r)]
    vv=[]
    for k,(d,rad) in enumerate(rings):
        for i in range(ns):
            t=math.tau*i/ns
            # Shallow symmetric molded geometry on the cheeks. The sole crown
            # remains a continuous contact band at exactly nominal radius.
            mm=rad-(.82*(.5+.5*math.cos(t*32))**3 if k in (3,6) else 0.)
            vv.append((x+d,y+mm*math.cos(t),z+mm*math.sin(t)))
    faces=[];uv=[]
    for j in range(len(rings)):
        k=(j+1)%len(rings)
        for i in range(ns):
            h=(i+1)%ns
            faces.append((j*ns+i,j*ns+h,k*ns+h,k*ns+i))
            uv.append(((i/ns,j/len(rings)),((i+1)/ns,j/len(rings)),((i+1)/ns,(j+1)/len(rings)),(i/ns,(j+1)/len(rings))))
    o=part(c,n,(vv,faces,uv),m)
    for f in o.data.polygons:f.use_smooth=True
    return o

def wheel_spokes(c,n,x,y,z,r,dep,m):
    verts=[];faces=[];uvs=[]
    for i in range(6):
        a=math.tau*(i+.1)/6
        def p(q,w):
            return (y+math.cos(a)*q-math.sin(a)*w,z+math.sin(a)*q+math.cos(a)*w)
        poly=[p(15,-7),p(r*.79,-8.5),p(r*.79,8.5),p(15,7)]
        v,f,u=blank(poly,flat(x-dep*.28),flat(x+dep*.28))
        off=len(verts);verts+=[(dd,e,h) for e,h,dd in v]
        faces+=[tuple(k+off for k in face) for face in f];uvs+=u
    return part(c,n,(verts,faces,uvs),m,.86)

def ring_rim(c,n,x,y,z,r,w,m):
    from h004_house_number import annulus
    v,f,u=annulus(y,z,r*.82,r*.70,x-w*.36,x+w*.36,96)
    o=part(c,n,([(a,b,c) for b,c,a in v],f,u),m,.51)
    return o

def harness(c,n,points,m):
    # Wide flat soft strap with a nonzero thickness and eased cloth edges.
    sec=[]
    path=catm(points)
    for i,p in enumerate(path):
        at=Vector(p)
        direction=(Vector(path[min(i+1,len(path)-1)])-Vector(path[max(0,i-1)])).normalized()
        xaxis=Vector((1.,0.,0.))
        xaxis=(xaxis-direction*direction.dot(xaxis)).normalized()
        section=direction.cross(xaxis).normalized()
        sec.append([tuple(at+xaxis*(10.4*math.cos(math.tau*j/20))+section*(1.32*math.sin(math.tau*j/20)))
                    for j in range(20)])
    return sweep(n,sec,c,m)

def basket(c,n,m):
    coords=[(119.,-165.,91.,flat(217.)),(125.,-173.,103.,flat(226.)),
            (139.,-193.,124.,lambda x,y: 324+(.039*y)),
            (134.,-187.,118.,lambda x,y: 327+(.039*y)),
            (129.,-181.,112.,lambda x,y: 316+(.039*y)),
            (117.,-163.,90.,flat(223.))]
    rows=[[(x,y,z(x,y)) for x,y in rounded(-w,w,a,b,19.)] for w,a,b,z in coords]
    return sweep(n,rows,c,m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H009 Aster • unoccupied city stroller",sc.collection)
    c["references"]=list(REFS)
    c["state"]="Open park pose; decorative harness, hinge, brake and suspension parts; not a manufacturing or use guide"
    running=collection("01 Four independent wheel assemblies",c)
    frame=collection("02 Fold-frame silhouette and armrest",c)
    cloth=collection("03 Curved support, hood, and storage",c)
    kit=collection("04 Five-point visual restraint detail",c)
    textile=paint_fabric(a.out)
    olive,_=mat("Muted moss • painted aluminium",.45,(.248,.272,.214),.14)
    bit,_=mat("Warm charcoal • molded components",.466,(.079,.067,.062))
    rubber,_=mat("Neutral warm carbon • tires",.724,(.058,.052,.049))
    bright,_=mat("Quiet bronze • wheel hardware",.382,(.317,.251,.169),.72)
    liner,_=mat("Umber charcoal • non-gloss web",.69,(.139,.108,.081))
    bind,_=mat("Mottled tan • harness band and binding",.71,(.235,.166,.106))
    latch,_=mat("Muted red clay • brake and buckle flag",.435,(.35,.158,.117))
    for tag,g,r,dep in (("Front",FRONT,FRONT[2],35.),("Rear",REAR,REAR[2],40.)):
        for side,sg in (("L",-1),("R",1)):
            xx,y,z=g;x=sg*xx
            stem=tag+"_"+side
            tire(running,stem+"_ground_tire",x,y,z,r,dep,rubber)
            ring_rim(running,stem+"_inset_rim",x,y,z,r,dep,olive)
            wheel_spokes(running,stem+"_cast_spoke_set",x,y,z,r,dep,bit)
            cyl_x(running,stem+"_hub",x-dep*.44,x+dep*.44,y,z,21.,bit,.91)
            cap0,cap1=sorted((x+sg*dep*.38,x+sg*dep*.51))
            cyl_x(running,stem+"_hub_cap",cap0,cap1,y,z,13.1,bright,.54)
    for side,sg in (("L",-1.),("R",1.)):
        pipe(frame,side+"_rear_support",[(sg*188,-295,95),(sg*181,-271,164),(sg*172,-186,354),
             (sg*166,-130,465),(sg*163,-90,508)],14.5,olive)
        pipe(frame,side+"_front_support",[(sg*166,221,74),(sg*168,230,142),(sg*172,193,285),
             (sg*169,84,427),(sg*162,-88,509)],14.5,olive)
        pipe(frame,side+"_push_yoke",[(sg*161,-88,509),(sg*172,-130,605),(sg*183,-258,849),
             (sg*174,-347,965),(sg*158,-365,1006)],14.3,olive)
        cyl_x(frame,side+"_molded_frame_pivot",sg*145-13.,sg*145+13.,-88,510,30.,bit,1.14)
        cyl_x(frame,side+"_swivel_strut_cover",sg*166-16.,sg*166+16.,224,126,16.7,bit,.95)
        cyl_x(frame,side+"_canopy_pivot",sg*187-8.,sg*187+8.,14,743,15.1,bit,1.30)
        pipe(frame,side+"_seat_bearing_rail",[(sg*149,-203,694),(sg*151,-158,591),
             (sg*148,-107,488),(sg*154,31,472),(sg*152,147,459)],10.4,olive)
    pipe(frame,"Push_handle_comfort_wrap",[(-158,-365,1006),(-126,-373,1018),(0,-376,1020),
          (126,-373,1018),(158,-365,1006)],16.7,liner,True,(0,0,1))
    pipe(frame,"Rear_brake_crossmember",[(-187,-291,123),(0,-287,124),(187,-291,123)],11.7,bit,True,(0,0,1))
    coat_rect(frame,"Brake_tread_tab",-37,37,-322,-281,121,133,latch,r=6.,ed=1.06)
    pipe(frame,"Padded_front_bumper",[(-155,103,518),(-149,148,556),(-118,157,569),
         (0,160,568),(118,157,569),(149,148,556),(155,103,518)],13.,liner,True,(0,1,0))
    coat_rect(frame,"Footrest_arched_front",-136,136,143,211,277,292,bit,r=16.0,ed=1.62)
    for side,sg in (("L",-1.),("R",1.)):
        pipe(frame,side+"_footrest_mount",[(sg*137,141,286),(sg*156,92,369),(sg*156,91,439)],8.1,olive)
        pipe(frame,side+"_front_bar_plug",[(sg*152,102,464),(sg*155,101,492),(sg*155,103,520)],9.9,bit)
    gr=seat_grid()
    panel_grid(cloth,"Contoured_seat_pad_and_back",gr,25.,textile)
    for side,j in (("L",1),("R",-2)):
        p=[(row[j][0],row[j][1]-1,row[j][2]+.3) for row in gr]
        pipe(cloth,side+"_seat_bound_edge",p,2.48,bind,False)
    hood=hood_grid()
    panel_grid(cloth,"Tensioned_three_panel_canopy_shell",hood,2.8,textile,"hood")
    for i,q in enumerate((10,23,37,-1),1):
        row=hood[q]
        p=[(x,y+.2,z+1.4) for x,y,z in row]
        pipe(cloth,"Canopy_arc_bound_seam_"+str(i),p,1.85 if i<4 else 3.5,bind,False,(0,1,0))
    for side,sg in (("L",-1),("R",1)):
        end=hood[-1][0 if sg <0 else -1]
        pipe(frame,side+"_canopy_return_arm",[(sg*187,14,743),(sg*(abs(end[0])-6),26,745),end],7.,olive,True,(0,-1,0))
        heel=hood[0][0 if sg<0 else -1]
        pipe(cloth,side+"_hood_rear_web_tie",[heel,(sg*169,-239,728),(sg*178,-210,752)],4.3,bind)
    basket(cloth,"Open_storage_sling",liner)
    for side,sg in (("L",-1.),("R",1.)):
        for i,(y,z1,ye,ze) in enumerate(((-140.,316.,-166.,400.),(87.,321.,112.,392.)),1):
            pipe(cloth,f"{side}_basket_retainer_{i}",[(sg*130,y,z1),(sg*149,(y+ye)/2,(z1+ze)/2),(sg*170,ye,ze)],4.8,bind)
    for side,sg in (("L",-1.),("R",1.)):
        harness(kit,side+"_shoulder_webbing",[(sg*56,-196,705),(sg*57,-173,679),(sg*56,-121,629),
                 (sg*45,-80,583),(sg*23,-41,543),(sg*9,-19,522)],bind)
        harness(kit,side+"_lap_webbing",[(sg*124,-81,509),(sg*97,-64,520),(sg*53,-44,524),(sg*15,-23,523)],bind)
    harness(kit,"Crotch_webbing",[(0,51,485),(0,39,504),(0,12,520),(0,-9,523)],bind)
    coat_rect(kit,"Harness_lock_faceted_body",-18.,18.,-34.,-5.,516.5,535.,bit,r=5.1,ed=1.65)
    coat_rect(kit,"Harness_lock_clay_insert",-9.,9.,-23.,-11.,535.,537.9,latch,r=3.1,ed=.69)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type in {"LIGHT","CAMERA"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} editable parts, got {len(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            deg=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or deg or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{n}: open edges {op}, degenerate {deg}, volume {vol}")
            rows.append({"part":n,"raw_open":raw,"validated_open":op,"volume_m3":vol})
        finally:bm.free()
    wheels=[]
    for tag,coord in (("Front",FRONT),("Rear",REAR)):
        for side,sg in (("L",-1),("R",1)):
            x,y,z=coord
            o=obs[f"{tag}_{side}_ground_tire"]
            point=ray(o,(sg*x,y,-12.),(0,0,1))
            close(point.z,0.,.095,"four rubber floor contacts")
            top=ray(o,(sg*x,y,z*2+12.),(0,0,-1))
            close(top.z,z*2,.113,"actual rolling diameter")
            item=obs[f"{tag}_{side}_hub"]
            near=ray(item,(sg*x,y,z+29),(0,0,-1)).z
            close(near,z+21.,.11,"hub axis matches tire")
            wheels.append({"wheel":tag+"_"+side,"z0_mm":round(point.z,3),"diameter_mm":round(top.z-point.z,3)})
    seat=obs["Contoured_seat_pad_and_back"]
    checks=[]
    for target,where in ((-89,489.),(-42,480.),(50,478.),(101,480.)):
        hit=ray(seat,(0,target,560.),(0,0,-1)).z
        close(hit,where,9.2,"true seat support envelope")
        checks.append(round(hit,3))
    basket=obs["Open_storage_sling"]
    catch=ray(basket,(0,-37.,364.),(0,0,-1)).z
    close(catch,223.,.11,"open cargo floor")
    canopy=obs["Tensioned_three_panel_canopy_shell"]
    cover=[]
    for y in (-195.,-119.,-33.):
        z=ray(canopy,(0,y,1025),(0,0,-1)).z
        if not 900.<z<962.:raise ValueError(f"hood arch inconsistent {y}: {z}")
        cover.append(round(z,3))
    hnames=("L_shoulder_webbing","R_shoulder_webbing","L_lap_webbing","R_lap_webbing","Crotch_webbing")
    if not all(n in obs for n in hnames):raise ValueError("five visible restraint straps missing")
    return {"format":label,"passed":True,"parts":rows,"actual_wheels":wheels,
            "seat_middle_profile_mm":checks,"canopy_coverage_mm":cover,"open_cargo_floor_mm":round(catch,3),
            "visual_harness_pieces":len(hnames),"scope":"Restraints, brake, folding, loads, occupant and standards not tested"}

def audit(a):
    load(a)
    result=verify(a.format)
    if a.format=="blend":
        images=[i for i in bpy.data.images if i.name.startswith("H009 Fabric")]
        if len(images)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in images):
            raise ValueError("native cloth maps not packed")
        result["packed_maps"]=3
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12))
            l,k=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or k!=b"JSON":raise ValueError("GLB header failure")
            mesh=json.loads(f.read(l))
        ims=mesh.get("images",[])
        if len(mesh.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in i for i in ims):
            raise ValueError("expected editable standalone parts and inlined fabric maps")
        result["embedded_maps"]=len(ims)
    print("H009 QA "+json.dumps(result),flush=True)

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a)
    sc=bpy.context.scene
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pref=bpy.context.preferences.addons["cycles"].preferences;pref.compute_device_type="OPTIX";pref.refresh_devices()
        if not any(d.type=="OPTIX" for d in pref.devices):raise RuntimeError("OptiX unavailable")
        for d in pref.devices:d.use=(d.type=="OPTIX")
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.235
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    matte,_=mat("Studio only • warm mid-gray limestone",.80,(.355,.323,.279))
    bpy.context.object.data.materials.append(matte)
    sc.world=bpy.data.worlds.new("Studio only • soft daylight");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.417,.469,.535,1.);bg.inputs["Strength"].default_value=.41
    for loc,power,sz,col in (((-1.3,1.29,2.14),255,1.43,(1.,.939,.857)),
                              ((1.05,-.82,1.5),167,1.17,(1.,.988,.931)),
                              ((.84,1.15,.96),78.,.87,(.897,.939,1.))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        o=bpy.context.object;o.data.energy=power;o.data.shape="DISK";o.data.size=sz;o.data.color=col;aim(o,(0,0,.56))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero":pos,focus,scale=(1.43,1.58,1.24),(0,-.053,.52),1.58
    elif a.view=="back":pos,focus,scale=(-1.42,-1.61,1.16),(0,-.077,.51),1.61
    elif a.view=="wheel":pos,focus,scale=(.72,.76,.43),(.04,.093,.197),.920
    else:pos,focus,scale=(.64,1.0,.88),(0,-.032,.714),.855
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
