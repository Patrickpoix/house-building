"""H031 • Larkspur, original continuous wall stair handrail visual model.

First-party arrangement references:
https://trade.richardburbidge.com/shop/stairparts/wall-mounted-handrail
https://stairfurb.co.uk/product/wall-mounted-oak-handrail/

Original smooth inclined hardwood shaft with two wall returns and three
offset metal saddles. No structural, building code, fall protection or
installation assurances. Stairs are just a disposable render witness.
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
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,mat,solid
from h002_boot_jack import blank,close,flat,material_beech,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,punch,upright

ID="H031"
REFS=("https://trade.richardburbidge.com/shop/stairparts/wall-mounted-handrail",
      "https://stairfurb.co.uk/product/wall-mounted-oak-handrail/")
RAIL="Continuous_ash_grip_and_rolled_wall_returns"
Y0=84.
RX=24.15
RZ=22.65
MID=664.
K=.523
H=628.
R=53.
PI=math.sqrt(1.+K*K)
SUPS=(("L",-484.),("C",-4.),("R",461.))
EXPECTED=43

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","installed"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN; size 320–3000; samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def zrail(x):return MID+K*x

def part(c,n,vfu,m,ed=0.):
    ob=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(ob,ed,.48)
    return ob

def yz(c,n,p,x0,x1,m,ed=0.):
    v,f,u=blank(p,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def arm_profile(z):
    # Simple cast cheek outline, with a genuine 0.99 mm relief at the saddle tip.
    return [(6.9,z-74.3),(22.0,z-72.83),(43.8,z-68.7),(65.5,z-55.7),(80.7,z-37.45),
            (87.4,z-30.24),(92.6,z-30.07),(92.6,z-29.08),(94.4,z-27.72),(96.3,z-30.35),
            (95.3,z-35.6),(81.3,z-46.9),(69.4,z-61.97),(52.1,z-73.6),(32.4,z-78.44),
            (10.8,z-81.5),(6.9,z-81.15)]

def area2(profile):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(profile,profile[1:]+profile[:1]))

def arm_chamfer(cx,profile):
    """Closed cast cheek, explicit edge break; no unstable bevel intersections at the relief."""
    if area2(profile)<0.:
        profile=profile[::-1]
    n=len(profile)
    normals=[]
    for (ay,az),(by,bz) in zip(profile,profile[1:]+profile[:1]):
        dy,dz=by-ay,bz-az
        dl=math.hypot(dy,dz)
        normals.append((-dz/dl,dy/dl))
    inset=.40
    inset_profile=[]
    for i,(y,z) in enumerate(profile):
        a,b=normals[i-1],normals[i]
        den=1.+a[0]*b[0]+a[1]*b[1]
        inset_profile.append((y+inset*(a[0]+b[0])/den,z+inset*(a[1]+b[1])/den))
    # Straight side webs and softly chamfered cheek edges retain 11.6 mm total width.
    rows=((-5.8,inset_profile),(-5.4,profile),(5.4,profile),(5.8,inset_profile))
    v=[(cx+x,y,z) for x,row in rows for y,z in row]
    f=[tuple(range(n-1,-1,-1)),tuple(range(3*n,4*n))]
    u=[[(v[i][1]/103.,(v[i][2]-profile[0][1])/76.+.5) for i in p] for p in f]
    run=[0.]
    for i in range(n):run.append(run[-1]+math.dist(profile[i],profile[(i+1)%n]))
    for j in range(len(rows)-1):
        for i in range(n):
            k=(i+1)%n;p=j*n
            f.append((p+i,p+k,p+n+k,p+n+i))
            a,b=run[i]/run[-1],run[i+1]/run[-1]
            lo,hi=(rows[j][0]+5.8)/11.6,(rows[j+1][0]+5.8)/11.6
            u.append(((a,lo),(b,lo),(b,hi),(a,hi)))
    return v,f,u

def front(c,n,p,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(p,flat(-y1),flat(-y0))),m,ed)

def path():
    # Pure analytic quarter turns with tangent-continuous meeting at both ends.
    q=[]
    for y,f in ((.87,.885),(1.51,.923),(2.71,.982),(5.8,1.),(12.,1.),(20.2,1.),(25.0,1.)):
        q.append((-H-R,y,zrail(-H-R),f))
    for i in range(32,-1,-1):
        a=math.pi*i/64.;x=-H-R*math.sin(a)
        q.append((x,Y0-R*(1.-math.cos(a)),zrail(x),1.))
    for i in range(1,66):
        x=-H+2.*H*i/65.
        q.append((x,Y0,zrail(x),1.))
    for i in range(1,33):
        a=math.pi*i/64.;x=H+R*math.sin(a)
        q.append((x,Y0-R*(1.-math.cos(a)),zrail(x),1.))
    for y,f in ((25.,1.),(20.2,1.),(12.,1.),(5.8,1.),(2.71,.982),(1.51,.923),(.87,.885)):
        q.append((H+R,y,zrail(H+R),f))
    return q

def grip(c,m):
    q=path();r=[];ns=72
    arc=[0.]
    for a,b in zip(q[:-1],q[1:]):arc.append(arc[-1]+math.dist(a[:3],b[:3]))
    for i,(x,y,z,k) in enumerate(q):
        p=Vector((x,y,z))
        d=(Vector(q[min(i+1,len(q)-1)][:3])-Vector(q[max(i-1,0)][:3])).normalized()
        z0=Vector((0.,0.,1.));up=(z0-d*d.dot(z0)).normalized();side=d.cross(up)
        for j in range(ns):
            a=math.tau*j/ns
            r.append(tuple(p+k*(RX*math.cos(a)*side+RZ*math.sin(a)*up)))
    f=[];u=[]
    for i in range(len(q)-1):
        for j in range(ns):
            k=(j+1)%ns;b=i*ns
            f.append((b+j,b+k,b+k+ns,b+j+ns))
            u.append(((j/ns,.06+arc[i]/443.),((j+1)/ns,.06+arc[i]/443.),
                      ((j+1)/ns,.06+arc[i+1]/443.),(j/ns,.06+arc[i+1]/443.)))
    for p,i in ((tuple(range(ns-1,-1,-1)),0),(tuple(range((len(q)-1)*ns,len(q)*ns)),len(q)-1)):
        xy=q[i];f.append(p)
        u.append([(.5+(r[j][0]-xy[0])/52.,.5+(r[j][2]-xy[2])/53.) for j in p])
    ob=part(c,RAIL,(r,f,u),m)
    for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
    return ob

def foot_z(x,y):return zrail(x)-PI*RZ*math.sqrt(1.-((y-Y0)/RX)**2)

def saddle(c,n,cx,xy,lo,hi,m,ed):
    """Tessellated closed saddle; avoid triangulating a curved surface as one ngon."""
    count=len(xy);rings=10;k=count*rings+1
    v=[];faces=[];u=[]
    for side in (lo,hi):
        v.append((cx,Y0,foot_z(cx,Y0)+side))
        for j in range(1,rings+1):
            t=j/rings
            for a,b in xy:
                x=cx+(a-cx)*t;y=Y0+(b-Y0)*t
                v.append((x,y,foot_z(x,y)+side))
    for b in (0,k):
        for j in range(count):
            q=(j+1)%count
            faces.append((b,b+1+j,b+1+q))
        for i in range(rings-1):
            a=b+1+i*count
            for j in range(count):
                q=(j+1)%count
                faces.append((a+j,a+q,a+q+count,a+j+count))
    a=1+(rings-1)*count
    for j in range(count):
        q=(j+1)%count;faces.append((a+j,a+q,a+q+k,a+j+k))
    u=[[(.5+(v[i][0]-cx)/55.,.5+(v[i][1]-Y0)/53.) for i in p] for p in faces]
    return part(c,n,(v,faces,u),m,ed)

def crown(c,s,x,metal,pad):
    xy=rounded(x-23.8,x+23.8,Y0-12.42,Y0+12.42,8.3)
    saddle(c,s+"_shaped_handgrip_saddle",x,xy,-5.1,-.48,metal,.46)
    p2=rounded(x-20.2,x+20.2,Y0-10.9,Y0+10.9,7.7)
    saddle(c,s+"_thin_isolating_handgrip_seat",x,p2,-.53,.12,pad,.22)
    for sg,n in ((-1.,"low"),(1.,"high")):
        xx=x+sg*13.1;y=Y0;z=foot_z(xx,y)
        vz=blank(circle(xx,y,2.76,42),flat(z-6.26),flat(z-4.35))
        part(c,s+"_"+n+"_saddle_recessed_fastener",vz,metal,.22)

def bracket(c,s,x,m,edge,steel,seal):
    z=zrail(x)
    bo=front(c,s+"_wall_rose_with_three_holes",rounded(x-22.6,x+22.6,z-93.9,z-32.3,11.1),
         .46,4.83,m,.72)
    face=front(c,s+"_separate_warm_metal_rosace",rounded(x-23.4,x+23.4,z-94.5,z-31.9,11.6),
         4.42,7.65,edge,.63)
    for label,(y,zq) in (("a",(-13.2,z-81.9)),("b",(13.1,z-81.9)),("c",(0.0,z-43.8))):
        xx=x+y
        q=front(c,"Temporary_mount_core",circle(xx,zq,2.43,48),-.29,8.58,m)
        r=front(c,"Temporary_mount_face",circle(xx,zq,2.48,48),3.69,8.62,m)
        punch(bo,q);punch(face,r)
        # Only visible stylized fastener heads and shafts; no size/installation claims.
        knit=front(c,s+"_wall_head_"+label,circle(xx,zq,3.45,46),6.89,8.29,steel,.29)
        cut=front(c,"Temporary_screw_slot",rounded(xx-2.02,xx+2.02,zq-.41,zq+.41,.32),7.81,8.93,steel)
        punch(knit,cut)
        front(c,s+"_wall_shank_"+label,circle(xx,zq,2.18,42),-16.1,7.05,steel,.28)
    front(c,s+"_back_contact_gasket",rounded(x-21.4,x+21.4,z-92.1,z-34.1,10.5),-.67,.70,seal,.29)
    # Offset cast arm retains a continuous modeled volume and rises to the concave saddle.
    part(c,s+"_rising_swept_offset_arm",arm_chamfer(x,arm_profile(z)),m)
    crown(c,s,x,m,seal)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H031 Larkspur • inclined hardwood wall handrail",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original solid handrail shape with shaped returns and three offset mount saddles. Geometry only, no installation or construction standards."
    wood=collection("01 Full continuous hardwood and both safe-looking curves",c)
    wall=collection("02 Three wall roses and offset handrail saddles",c)
    ash=material_beech(cfg.out);ash.name="Silky honey hardwood • long hand-finished grain"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech "):im.name=im.name.replace("H002 Beech ","H031 Hardwood ")
    bronze,_=mat("Soft umber • painted bronze bracket core",.453,(.159,.108,.076),.54)
    trim,_=mat("Smoked tobacco • thin wall crown trim",.442,(.255,.172,.107),.60)
    steel,_=mat("Warm nickel • recessed fastener faces",.364,(.385,.355,.301),.68)
    liner,_=mat("Dark soft saddle gasket",.721,(.096,.078,.062))
    grip(wood,ash)
    for s,x in SUPS:bracket(wall,s,x,bronze,trim,steel,liner)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, {EXPECTED} expected")
    parts=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            min_area=min((f.calc_area() for f in bm.faces),default=0.)
            if bad or not o.data.uv_layers or v<=0 or min_area<1e-14:
                raise ValueError(f"{n}: open={bad}, volume_m3={v}, min_face_m2={min_area}, uv_layers={len(o.data.uv_layers)}")
            if n.endswith("_rising_swept_offset_arm"):
                outline=abs(area2(arm_profile(0.)))*.5
                close(v*1.e9,outline*11.6,85.,"cast arm volume plausibly matches independent extrusion")
            parts.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    g=obs[RAIL]
    supports=[]
    for s,x in SUPS:
        z=zrail(x)
        rear=ray(g,(x,30.,z),(0,1,0)).y
        close(rear,Y0-RX,.15,"clearance behind continuous graspable section")
        a=ray(g,(x,Y0,z-50.),(0,0,1)).z
        g0=ray(obs[s+"_thin_isolating_handgrip_seat"],(x,Y0,z-12.),(0,0,-1)).z
        close(a,foot_z(x,Y0),.22,"actual inclined hardwood underside")
        close(g0,a,.29,"isolator below actual wooden section")
        supports.append([s,round(rear,3),round(g0-a,3)])
    for sign in (-1.,1.):
        x=sign*(H+R);z=zrail(x)
        close(ray(g,(x,-9.0,z),(0,1,0)).y,.87,.13,"deflected end actually returns to wall")
    res=[[min(bnd(o,i,min) for o in obs.values()) for i in range(3)],
         [max(bnd(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":parts,"bounds_mm":res,"support_probes":supports,
            "scope":"Visual distances independent of construction or accessibility compliance"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        i=[x for x in bpy.data.images if x.name.startswith("H031 Hardwood ")]
        if len(i)!=3 or any(not x.packed_file or tuple(x.size)!=(2048,2048) for x in i):
            raise ValueError("three packed 2K maps expected")
        d["native_packed_wood_maps"]=len(i)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            data=json.loads(p.read(k))
        ims=data.get("images",[])
        if len(data.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in i for i in ims):
            raise ValueError("separate geometry and embedded map images expected")
        d["glb_embedded_wood_maps"]=len(ims)
    print("H031 QA "+json.dumps(d),flush=True)

def stage(sc,steps):
    col=collection("Photo only • dark neutrals and stair-scale witness",sc.collection)
    umber,_=mat("Photo only • smoke taupe limewash wall",.856,(.099,.075,.055))
    coat_rect(col,"Photo large warm architectural wall",-1970.,1970.,-90.,-.74,-1240.,2099.,
              umber,r=20.,ed=1.1)
    if not steps:return
    dark,_=mat("Photo only • stair dark clay oxide riser",.824,(.119,.082,.055))
    treads,_=mat("Photo only • ebonized chestnut treads",.738,(.157,.111,.070))
    ext=-1080.
    for i in range(8):
        a=ext+i*256.;b=a+256.;z=-649.+134.*i
        coat_rect(col,"Photo floor stair block",a,b,-.42,624.,-746.,z,dark,r=4.4,ed=2.25)
        coat_rect(col,"Photo rounded stair nose",a-7.,b-1.,-.61,628.,z-7.,z+14.,treads,r=4.42,ed=2.20)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view=="installed")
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
    sc.view_settings.exposure=-1.54
    sc.world=bpy.data.worlds.new("Photo only • dark stone room bounce");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.432,.461,.495,1.)
    k.inputs["Strength"].default_value=.37
    for pos,power,sz,col in (((-.744,.753,1.53),170.,.656,(1.,.926,.832)),
                              ((.911,.679,1.406),110.,.771,(1.,.969,.905)),
                              ((.336,.513,.541),48.,.521,(.893,.935,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,.064,.655))
    if a.view=="hero":pos,focus,scale=(.717,2.12,1.304),(0,.047,.656),1.67
    elif a.view=="installed":pos,focus,scale=(.823,2.17,1.237),(0,.11,.354),1.99
    else:pos,focus,scale=(.757,.701,1.065),(.475,.05,.859),.394
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
