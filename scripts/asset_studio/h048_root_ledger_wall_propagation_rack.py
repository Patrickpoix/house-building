"""H048 • Root Ledger, original wall-mounted four-tube rooting rack.
Functional typology references, not matched products:
https://modernsprout.com/products/cloud-propagation
https://plantsome.ca/products/glass-propagation-tube-s
Closed glass walls, open glass mouths, visible water menisci, and lift-off rail.
Cutting/roots are illustrative render witnesses only, not enclosed in asset models.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,material_beech,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H048"
REFS=("https://modernsprout.com/products/cloud-propagation","https://plantsome.ca/products/glass-propagation-tube-s")
FAMILY="H048 Warm Hardwood "
WALL="Fixed_wall_screw_plate_with_true_key_slots"
WEDGE="Fixed_wall_lift_off_dovetail_cleat_wedge"
REC="Removable_opposed_lift_off_cleat_receiver"
MOVE="02 • Removable whole oak board, individual tube saddles, roots wells"
EXPECTED=37
YV=43.78
SPEC=(("A",-108.,119.6,106.65,14.19,57.2),
      ("B",-36.,136.1,114.4,14.41,69.3),
      ("C",36.,126.8,112.36,14.15,62.1),
      ("D",108.,143.,119.38,14.3,74.2))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","clean","lift","cleat","roots","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file() or not (p/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=p/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=p/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("asset outputs must remain in the local Studio")
    return a

def part(c,n,q,m,pose=lambda a,b,c:(a,b,c)):
    v,f,u=q
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def wafer(c,n,p,y0,y1,m):
    return part(c,n,blank(p,flat(y0),flat(y1)),m,lambda x,z,y:(x,y,z))

def crossbar(c,n,p,x0,x1,m):
    return part(c,n,blank(p,flat(x0),flat(x1)),m,lambda y,z,x:(x,y,z))

def turned(c,n,x,y,stations,m,cyclic=False):
    N=112
    rows=[[(x+r*math.cos(math.tau*i/N),y+r*math.sin(math.tau*i/N),z) for i in range(N)] for r,z in stations]
    v=[a for row in rows for a in row];f=[];u=[]
    if not cyclic:
        f.append(tuple(range(N-1,-1,-1)));u.append([(.5+(v[i][0]-x)/34.,.5+(v[i][1]-y)/34.) for i in f[-1]])
    for i in range(len(rows) if cyclic else len(rows)-1):
        a=i*N;b=((i+1)%len(rows))*N
        for k in range(N):
            q=(k+1)%N;f.append((a+k,a+q,b+q,b+k))
            u.append(((k/N,v[a+k][2]/159.),((k+1)/N,v[a+q][2]/159.),
                      ((k+1)/N,v[b+q][2]/159.),(k/N,v[b+k][2]/159.)))
    if not cyclic:
        f.append(tuple(range((len(rows)-1)*N,len(rows)*N)))
        u.append([(.5+(v[i][0]-x)/34.,.5+(v[i][1]-y)/34.) for i in f[-1]])
    o=part(c,n,(v,f,u),m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def glass_profile(top,L,r):
    b=top-L
    return ((2.69,b+.15),(5.1,b+.58),(7.98,b+1.71),(10.51,b+3.74),
            (12.36,b+6.94),(r-.62,b+10.76),(r-.18,b+13.90),(r,b+17.),
            (r,top-5.05),(r+.20,top-4.19),(r+.71,top-3.47),(r+1.44,top-2.87),
            (r+1.72,top-2.41),(r+1.72,top-1.23),(r+1.54,top-.54),(r+.98,top-.04),
            (r+.57,top),(r-.96,top-.01),(r-1.33,top-.42),(r-1.49,top-1.01),
            (r-1.49,top-15.9),(r-1.49,b+17.),(r-1.66,b+13.34),(r-2.2,b+10.5),
            (r-3.87,b+7.04),(r-6.18,b+4.59),(r-8.83,b+3.19),(r-11.55,b+2.96),(1.52,b+2.95))

def water_profile(top,L,r,h):
    b=top-L;s=b+h
    return ((1.68,b+3.36),(4.15,b+3.58),(6.45,b+4.63),(8.67,b+6.59),
            (10.47,b+9.8),(r-2.23,b+13.75),(r-2.03,b+19.),
            (r-2.03,s-1.06),(r-2.02,s-.42),(r-2.02,s),
            (r-2.17,s+.277),(r-2.41,s+.195),(r-3.21,s+.065),(r-5.6,s+.008),(2.18,s))

def wall_rail(c,m):
    wood,bronze,body,seal,glass,water,head=m
    x=(-137.,-56.4,56.4,137.)
    q=((-113.,94.1,3.19,6.22,2.91),(0.,94.1,3.19,6.22,2.91),(113.,94.1,3.19,6.22,2.91))
    part(c,WALL,skin(x,q,.75,4.3,(78.4,117.4),steps=12),body,lambda x,z,y:(x,y,z))
    p=[(4.02,87.0),(7.93,87.0),(12.2,91.1),(12.2,104.0),(4.25,114.7),(4.02,114.7)]
    crossbar(c,WEDGE,p,-134.,134.,body)
    for i,x in enumerate((-113.,0.,113.),1):
        z=94.1
        wafer(c,f"Wall_mount_hidden_fastener_shaft_{i}",circle(x,z,2.34,54),-2.83,5.71,head)
        a=annulus(x,z,5.71,2.49,4.25,5.33,64)
        part(c,f"Wall_flange_separate_washer_{i}",a,bronze,lambda x,z,y:(x,y,z))
        wafer(c,f"Wall_fastener_head_{i}",circle(x,z,3.74,48),5.28,7.49,head)

def board(c,m):
    wood,bronze,body,seal,glass,water,head=m
    p=[(4.05,115.1),(12.28,104.46),(17.23,104.46),(17.23,120.92),(4.05,120.92)]
    crossbar(c,REC,p,-134.4,134.4,bronze)
    # Chunky soft-bullnose plank with tight highlights, not a flat wall decal.
    rows=((143.8,29.47,12.6,12.42),(147.08,31.8,13.8,13.36),(151.18,34.2,15.2,15.62),
          (152.22,34.8,15.6,18.31),(151.43,33.94,14.9,21.89),(148.9,31.1,13.42,23.21))
    vv=[(x,y,z) for w,h,r,y in rows for x,z in rounded(-w,w,99.1-h,99.1+h,r)]
    K=36;f=[tuple(range(K-1,-1,-1))]
    for i in range(len(rows)-1):
        a=i*K
        for j in range(K):
            k=(j+1)%K;f.append((a+j,a+k,a+k+K,a+j+K))
    f.append(tuple(range((len(rows)-1)*K,len(rows)*K)))
    u=[[(.5+vv[i][0]/306.,(vv[i][2]-63.+.17*vv[i][1])/72.) for i in q] for q in f]
    o=solid("Visible_bullnose_ash_rail_board",vv,f,u,wood,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4

def tube_components(c,ms):
    wood,bronze,body,seal,glass,water,head=ms
    for n,x,t,L,r,h in SPEC:
        u=t-3.97;z=min(u-7.0,121.75)
        turned(c,n+"_Hollow_open_glass_rooting_tube",x,YV,glass_profile(t,L,r),glass)
        turned(c,n+"_Independent_water_fill_with_meniscus",x,YV,water_profile(t,L,r,h),water)
        turned(c,n+"_Bronze_glass_hanger_ring",x,YV,
               ((r+4.52,u-5.8),(r+5.02,u-5.15),(r+5.02,u-1.84),(r+4.64,u-.81),
                (r+.46,u-.81),(r+.40,u-1.38),(r+.40,u-5.31),(r+.62,u-5.8)),bronze,True)
        turned(c,n+"_Flexible_ring_seat_isolator",x,YV,
               ((r+2.82,u-1.13),(r+2.86,u-.61),(r+2.66,u-.035),(r+.34,u-.02),
                (r+.31,u-.49),(r+.40,u-1.0)),seal,True)
        p=[(22.83,z-6.55),(24.62,z-7.15),(27.41,u-8.73),(28.70,u-6.03),
           (28.52,u-3.37),(25.87,u-3.),(24.10,z+3.30),(22.23,z+3.02)]
        crossbar(c,n+"_Flared_bronze_ring_mount_saddle",p,x-8.03,x+8.03,bronze)
        wafer(c,n+"_Visible_recessed_board_attachment_cap",circle(x,z-1.0,2.89,46),21.95,26.32,head)

def optical(n,clr,r,ior):
    m,b=mat(n,r,clr);b.inputs["Transmission Weight"].default_value=1.;b.inputs["IOR"].default_value=ior
    return m

def materials(out):
    wood=material_beech(out);wood.name="H048 honey ash • visible removable cleat board"
    for i in bpy.data.images:
        if i.name.startswith("H002 Beech "):i.name=i.name.replace("H002 Beech ",FAMILY)
    return (wood,mat("H048 warm smoked bronze • cradle arms",.413,(.303,.196,.113),.66)[0],
            mat("H048 graphite umber • hidden wall cleat",.512,(.101,.080,.057),.41)[0],
            mat("H048 dark olive elastomer • tube isolator",.784,(.044,.051,.039))[0],
            optical("H048 low-iron glass • true wall volume",(.966,.988,.986),.08,1.465),
            optical("H048 subtle blue-green transparent water",(.899,.962,.928),.082,1.333),
            mat("H048 muted nickel • visible retained pins",.395,(.298,.260,.206),.65)[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H048 Root Ledger • independent wall mount and four hydroponic rooting tubes",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original visual wall stand, removable tubes, distinct water volumes. Plant witnesses used only in photos."
    m=materials(a.out)
    wall_rail(collection("01 • Wall-side bracket and fasteners",c),m)
    d=collection(MOVE,c);board(d,m);tube_components(d,m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=150.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(a/1000. for a in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*a for a in o.matrix_world@q) if ok else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    data=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or vol<=0. or not o.data.uv_layers or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n==WALL and e!=-4:raise ValueError("three real wall screw cutouts must survive")
            if n.endswith("_Bronze_glass_hanger_ring") and e!=0:raise ValueError("a retaining ring is no longer open")
            data.append((n,raw,bad,round(vol,14),e))
        finally:bm.free()
    gaps=[]
    for n,x,t,L,r,h in SPEC:
        b=t-L;g=obs[n+"_Hollow_open_glass_rooting_tube"];w=obs[n+"_Independent_water_fill_with_meniscus"]
        p=cast(g,(x,YV,t+12.),(0,0,-1),L+28.)
        q=cast(w,(x,YV,t+12.),(0,0,-1),L+28.)
        if p is None or q is None:raise ValueError("rooting tube open mouth or separate liquid missing")
        close(p[2],b+2.95,.09,"actual open tube through to base")
        close(q[2],b+h,.08,"independent liquid surface")
        z=b+(L-20.)*.65
        g0=cast(g,(x,YV,z),(1,0,0),21.)
        g1=cast(w,(x,YV,z),(1,0,0),21.)
        if g0 is None:raise ValueError("tube wall interior missing")
        if z<b+h and (g1 is None or not .32<g0[0]-g1[0]<1.1):
            raise ValueError("water model overlaps the glass wall")
        rr=obs[n+"_Bronze_glass_hanger_ring"]
        pr=cast(rr,(x,YV,t+13.),(0,0,-1),45.)
        if pr is not None:raise ValueError("removable glass passage obstructed in ring")
        p0=cast(g,(x+23.,YV,t-1.91),(-1,0,0),20.)
        p1=cast(rr,(x,YV,t-6.),(1,0,0),22.)
        if p0 is None or p1 is None or not .95<p0[0]-p1[0]<1.52:
            raise ValueError("rolled lip no longer retains tube at real ring")
        gaps.append([n,round(t-(b+h),3),round(p0[0]-p1[0],3)])
    rail=obs[WALL]
    for x in (-113.,0.,113.):
        if cast(rail,(x,-8.,94.1),(0,1,0),24.) is not None:
            raise ValueError("nominal screwed wall mounts are not through-open")
    p=cast(obs[WEDGE],(0.,8.,124.),(0,0,-1),44.)
    q=cast(obs[REC],(0.,8.,91.),(0,0,1),47.)
    if p is None or q is None or not .10<q[2]-p[2]<.91:
        raise ValueError("lift-off complementary wall cleat needs real seated clearance")
    return {"format":label,"passed":True,"parts":data,"tube_holes_and_water":gaps,
            "assembled_cleat_seam_mm":round(q[2]-p[2],3),"four_independent_vessels":4}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        im=[x for x in bpy.data.images if x.name.startswith(FAMILY)]
        if len(im)!=3 or any(not x.packed_file or tuple(x.size)!=(2048,2048) for x in im):raise ValueError("packed native hardwood 2K maps")
        d["native_packed_hardwood_maps"]=len(im)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        im=q.get("images",[])
        tm=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q.get("materials",[])]
        if len(q.get("meshes",[]))!=EXPECTED or len(im)<3 or sum(a>.9 for a in tm)!=2 or any("bufferView" not in p for p in im):
            raise ValueError("GLB parts, different transmit materials or embedded maps")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UVs missing")
        d["glb_transmitting_and_embedded"]=[2,len(im)]
    print("H048 QA "+json.dumps(d),flush=True)

def leaf(c,n,start,end,width,m,vein):
    a=Vector(start);b=Vector(end);d=b-a
    # Local lamina spreads laterally in the camera-visible plane with a central ridge.
    lateral=d.cross(Vector((0.,1.,0.))).normalized()
    norm=lateral.cross(d).normalized()
    if norm.y<0.:norm=-norm
    rows=[]
    for j in range(31):
        t=j/30.
        ch=max(.018,math.sin(math.pi*t)**.89*(1.13-.36*t))
        for i in range(19):
            q=2.*i/18.-1.
            off=width*ch*q
            fork=(.084*abs(q)**1.6*math.exp(-((t-.15)/.13)**2))
            p=a+d*(t+fork*(1.-t))+lateral*(off+.77*math.sin(math.pi*t))
            p+=norm*(.62*math.sin(2.*math.pi*t)*q+ch*(1.-q*q)*2.4+.33*math.sin(9.*t+q*3.)*ch*abs(q))
            rows.append(tuple(p))
    K=19;J=31;Q=J*K
    v=rows+[tuple(Vector(p)-norm*.58) for p in rows]
    f=[]
    for k in (0,Q):
        for j in range(J-1):
            for i in range(K-1):
                a=k+j*K+i;f.append((a,a+1,a+1+K,a+K))
    for j in (0,J-1):
        for i in range(K-1):
            a=j*K+i;f.append((a,a+1,a+1+Q,a+Q))
    for i in (0,K-1):
        for j in range(J-1):
            a=j*K+i;f.append((a,a+K,a+K+Q,a+Q))
    u=[[(j%K/(K-1),(j%Q)//K/(J-1)) for j in p] for p in f]
    o=solid(n,v,f,u,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=p.index<(J-1)*(K-1)*2
    def at(k,j):
        return tuple(Vector(rows[k*K+j])+norm*.14)
    path=[at(j,K//2) for j in range(2,J-2)]
    pipe(c,n+"_primary_midvein_photo",path,.287,vein,False,reference=(0,1,0))
    for q in (-1,1):
        for row in (7,12,17,22):
            p=[at(row,K//2),at(row+1,9+q*3),at(row+2,9+q*6),at(row+2,9+q*8)]
            pipe(c,n+f"_secondary_vein_{q:+}_{row:02d}_photo",p,.145,vein,False,reference=(0,1,0))

def cuttings(c,which=None):
    m,_=mat("Photo only • alive moss-green water cutting stems",.631,(.183,.287,.087))
    ro,_=mat("Photo only • small pale submerged roots",.713,(.524,.331,.153))
    vein,_=mat("Photo only • quiet yellow-green leaf veins",.552,(.206,.342,.093))
    a,_=mat("Photo only • satin olive leaf",.433,(.178,.342,.093))
    b,_=mat("Photo only • fresh soft sage leaf",.452,(.241,.376,.122))
    for j,(tag,x,t,L,r,h) in enumerate(SPEC):
        if which is not None and tag!=which:continue
        sg=-1. if j%2==0 else 1.
        z=t-L
        paths=[(x+sg*1.35,YV-.84,z+28.4),(x+sg*1.35,YV,z+41.35),(x+.4,YV+1.7,z+55.6),
               (x-.71,YV,t-6.2),(x+sg*1.15,YV+3.7,t+16.8),
               (x+sg*10.2,YV+8.79,t+43.6),(x+sg*21.1,YV+4.66,t+56.6)]
        pipe(c,tag+"_cutting_photo_stem",paths,1.37,m,True)
        for i,(p,q,c1) in enumerate((
            (paths[4],(x-sg*(20.1+j*2.2),YV+4.51,t+44.45),16.3),
            (paths[5],(x+sg*(35.7+j),YV+5.11,t+65.74),18.4),
            ((x+sg*(11.64),YV+8.37,t+46.46),(x+sg*6.1,YV+7.6,t+91.1),14.2))):
            leaf(c,tag+f"_cutting_photo_leaf_{i+1}",p,q,c1,(a,b)[(i+j)%2],vein)
        rr=[]
        zp=paths[2][2]
        for i in range(6):
            q=i*math.tau/6.+j*.31;dx,dy=math.cos(q),math.sin(q)
            path=[(x+.42,YV+1.63,zp),
                  (x+2.3*dx,YV+2.3*dy,zp-4.3),
                  (x+5.35*dx,YV+4.7*dy,zp-11.1-i*.61),
                  (x+5.21*dx-1.62*dy,YV+5.32*dy+1.81*dx,zp-21.38-i*.31),
                  (x+7.48*dx,YV+7.41*dy,zp-29.55-i*.68)]
            pipe(c,tag+f"_submerged_root_{i+1}_photo",path,.452+.046*(i%3),ro,True)
            q0=path[2];q1=path[3]
            fork=[q0,((q0[0]+q1[0])*.5+.98*dy,(q0[1]+q1[1])*.5-.85*dx,(q0[2]+q1[2])*.5-1.9),
                  (q1[0]+2.7*dy,q1[1]-2.81*dx,q1[2]-4.74)]
            pipe(c,tag+f"_fine_secondary_root_{i+1}_photo",fork,.27,ro,False,reference=(.4,.6,.87))

def stage(sc,view):
    c=collection("Photo only • dark muted gray-green mineral wall",sc.collection)
    w,_=mat("Photo only • muted blue sage walls",.871,(.112,.153,.152))
    wood,_=mat("Photo only • butter brown window-jamb edge",.807,(.182,.128,.084))
    coat_rect(c,"Photo quiet plaster plane",-585.,585.,-54.,-.44,-273.,638.,w,r=12.8,ed=0.)
    if view=="installed":
        coat_rect(c,"Photo partial warm window trim",185.,211.,-.6,22.6,-247.,556.,wood,r=3.28,ed=0.)
        coat_rect(c,"Photo bottom wall molding",-460.,720.,-.4,12.5,-141.,-120.,wood,r=4.2,ed=0.)
    if view in ("hero","roots","installed"):cuttings(c)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view=="cleat" and a.format!="blend":raise ValueError("lift-off exploded photo uses actual native collections")
    load(a);sc=bpy.context.scene
    if a.view=="lift":
        xz=(.002,.037,.063)
        for n in ("D_Hollow_open_glass_rooting_tube","D_Independent_water_fill_with_meniscus"):
            sc.objects[n].location+=Vector(xz)
    elif a.view=="cleat":
        for o in bpy.data.collections[MOVE].all_objects:
            o.location.y+=.058;o.location.z+=.043
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.transmission_bounces=11;sc.cycles.max_bounces=14
    if a.device=="OPTIX":
        q=bpy.context.preferences.addons["cycles"].preferences;q.compute_device_type="OPTIX";q.refresh_devices()
        if not any(d.type=="OPTIX" for d in q.devices):raise RuntimeError("OptiX unavailable")
        for d in q.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.78);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.18
    sc.world=bpy.data.worlds.new("Photo only • subdued cool-green window bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.489,.562,.606,1.)
    bg.inputs["Strength"].default_value=.36
    for n,p,w,width,height,clr,look in (
        ("Wide warm wood light",(-.245,.301,.338),12.6,.166,.278,(1.,.898,.754),(0.,.04,.113)),
        ("Cool edge glass highlight",(.238,.236,.272),8.7,.124,.271,(.834,.935,1.),(-.027,.046,.077)),
        ("Soft luminous underside",(-.058,.186,.035),2.2,.095,.171,(1.,.94,.831),(.074,.043,.070)),
        ("Leaf edge",(.038,.12,.313),3.7,.136,.102,(1.,.950,.822),(.01,.046,.175))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object;l.name="Photo only • "+n
        l.data.energy=w;l.data.shape="RECTANGLE";l.data.size=width;l.data.size_y=height;l.data.color=clr;aim(l,look)
    if a.view=="hero":pos,look,zoom=(.104,.513,.253),(0.,.029,.115),.415
    elif a.view=="clean":pos,look,zoom=(.133,.447,.228),(0.,.029,.078),.388
    elif a.view=="lift":pos,look,zoom=(.184,.415,.249),(.011,.044,.108),.405
    elif a.view=="cleat":pos,look,zoom=(.223,.372,.255),(0.,.057,.101),.400
    elif a.view=="roots":pos,look,zoom=(.117,.261,.161),(.047,.043,.073),.169
    else:pos,look,zoom=(.085,.590,.266),(.037,.029,.122),.515
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.001;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
