"""H037 • Ember Bay, an original Type-22-like wall-mounted hydronic panel radiator.
Functional reference typologies: Stelrad Type 22 and Purmo Compact.
https://www.stelrad.com/radiators/type-22-radiators/
https://www.purmo.com/en-gb/products/14357/compact/
Not a heat, pressure, water, electrical, installation or safety specification.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle

ID="H037"
REFS=("https://www.stelrad.com/radiators/type-22-radiators/",
      "https://www.purmo.com/en-gb/products/14357/compact/")
NFIN=31
NSLOT=32
GNAME="Lift_off_crowned_top_grille_32_true_openings"
PANELS=("Front_outward_stamped_water_jacket","Front_inward_water_jacket",
        "Rear_outward_stamped_water_jacket","Rear_inward_water_jacket")
YNOM=(125.6,109.3,32.9,48.6)
DIR=(1.,-1.,-1.,1.)
AMP=(5.2,2.43,3.15,2.05)
XL,XR=-500.,500.
ZY0,ZY1=115.7,562.6
YB,YF=22.2,138.3
EXPECTED=107

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","service","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file() or not (p/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=p/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=p/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("local Studio output only")
    return a

def part(c,n,vfu,m,pose=lambda x,y,z:(x,y,z)):
    v,f,u=vfu
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def xz(c,n,p,y0,y1,m):return part(c,n,blank(p,flat(y0),flat(y1)),m,lambda x,z,y:(x,y,z))
def yz(c,n,p,x0,x1,m):return part(c,n,blank(p,flat(x0),flat(x1)),m,lambda y,z,x:(x,y,z))

def face_ring(c,n,p,q,lo,hi,m,pose):
    assert len(p)==len(q)
    v=[(x,y,z) for ring,z in ((p,lo),(p,hi),(q,hi),(q,lo)) for x,y in ring]
    k=len(p);f=[]
    for i in range(4):
        a=i*k;b=((i+1)%4)*k
        for j in range(k):
            jj=(j+1)%k
            f.append((a+j,a+jj,b+jj,b+j))
    u=[[(v[i][0]/1000.+.5,v[i][1]/580.) for i in p] for p in f]
    return part(c,n,(v,f,u),m,pose)

def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)

def stamp_y(k,x,z):
    t=smooth((475.-abs(x))/39.)*smooth((z-ZY0)/41.)*smooth((ZY1-z)/40.)
    cos=(.5+.5*math.cos(math.tau*x/30.4))**3.1
    return YNOM[k]+DIR[k]*AMP[k]*t*cos

def stamp(c,k,m):
    nx,nz=257,43
    v=[];f=[];a=nx*nz
    for layer in (0,1):
        for j in range(nz):
            z=ZY0+(ZY1-ZY0)*j/(nz-1)
            w=482.-3.1*((1.-smooth((z-ZY0)/13.))+(1.-smooth((ZY1-z)/13.)))
            for i in range(nx):
                x=w*(2.*i/(nx-1)-1.)
                v.append((x,stamp_y(k,x,z)-layer*DIR[k]*1.43,z))
    for b in (0,a):
        for j in range(nz-1):
            for i in range(nx-1):
                h=b+j*nx+i;f.append((h,h+1,h+1+nx,h+nx))
    for j in (0,nz-1):
        for i in range(nx-1):
            h=j*nx+i;f.append((h,h+1,h+1+a,h+a))
    for i in (0,nx-1):
        for j in range(nz-1):
            h=j*nx+i;f.append((h,h+nx,h+nx+a,h+a))
    u=[[(.5+v[i][0]/971.,(v[i][2]-ZY0)/(ZY1-ZY0)) for i in q] for q in f]
    o=part(c,PANELS[k],(v,f,u),m)
    for p in o.data.polygons:p.use_smooth=p.index<2*(nx-1)*(nz-1)
    return o

def header(c,n,x0,x1,y,z,outer,inr,m):
    return part(c,n,annulus(y,z,outer,inr,x0,x1,56),m,lambda y,z,x:(x,y,z))

def jackets(c,ms):
    shell,trim,core,dark,brass,steel=ms
    for k in range(4):stamp(c,k,shell if k==0 else (trim if k==2 else core))
    for tag,y0,y1 in (("F",109.5,125.2),("B",33.2,48.4)):
        p=rounded(-483.,483.,116.,562.35,9.4)
        q=rounded(-472.3,472.3,124.6,552.7,7.9)
        face_ring(c,tag+"_continuous_weld_seam_frame",p,q,y0,y1,trim,lambda x,z,y:(x,y,z))
        for name,z in (("bottom",138.),("top",540.5)):
            # Header ends are held behind the welded face frame.
            header(c,tag+"_"+name+"_hollow_internal_header",-472.8,472.8,(y0+y1)*.5,z,7.7,5.6,core)

def fin(c,n,cx,near,direction,m):
    # Thickness-normal mitered fold; two open vertical convection slots in each bay.
    def ge(x,y):return cx+x,near+direction*y
    profile=[ge(i,j) for i,j in ((-13.1,.0),(-10.1,.0),(-5.55,19.2),(-3.95,22.7),
                                (3.95,22.7),(5.55,19.2),(10.1,.0),(13.1,.0))]
    normals=[]
    for (a,b),(x,y) in zip(profile,profile[1:]):
        d=math.hypot(x-a,y-b)
        normals.append((-(y-b)/d,(x-a)/d))
    normals=[normals[0]]+normals+[normals[-1]]
    offsets=[]
    for a,b in zip(normals,normals[1:]):
        g=.325/(1.+a[0]*b[0]+a[1]*b[1])
        offsets.append((g*(a[0]+b[0]),g*(a[1]+b[1])))
    k=len(profile);v=[]
    for upper in (False,True):
        for sign in (-1.,1.):
            for (x,y),(a,b) in zip(profile,offsets):
                t=abs(y-near)/22.7
                z=(533.5-8.1*t if upper else 146.3+8.7*t)
                v.append((x+sign*a,y+sign*b,z))
    f=[]
    for i in range(k-1):
        j=i+1
        f.extend(((i,j,j+k,i+k),(i+2*k,j+2*k,j+3*k,i+3*k),
                  (i,j,j+2*k,i+2*k),(i+k,j+k,j+3*k,i+3*k)))
    for i in (0,k-1):f.append((i,i+k,i+3*k,i+2*k))
    u=[[(.5+(v[i][0]-cx)/33.,(v[i][2]-140.)/400.) for i in p] for p in f]
    return part(c,n,(v,f,u),m)

def bank(c,ms):
    shell,trim,core,dark,brass,steel=ms
    for tag,y,sg in (("F",108.63,-1.),("B",49.4,1.)):
        for j in range(NFIN):fin(c,f"{tag}_folded_convector_break_{j+1:02d}",(j-15)*30.4,y,sg,core)
        for lab,z in (("lower",148.2),("upper",530.0)):
            coat_rect(c,tag+"_"+lab+"_fin_contact_strap",-467.,467.,y-.68,y+.68,z-4.4,z+4.4,core,r=.56,ed=0.)

def crown(y):return 570.5-.00113*(y-(YB+YF)/2.)**2

def vent_cell():
    v=[];f=[];mapv={}
    def vertex(x,y,layer):
        p=(round(x,7),round(y,7),layer)
        if p not in mapv:
            mapv[p]=len(v);v.append((x,y,crown(y)-1.42*layer))
        return mapv[p]
    w=(XR-XL)/NSLOT
    for i in range(NSLOT):
        a,b=XL+i*w,XL+(i+1)*w;x=(a+b)/2.
        y=(YB+YF)/2.;yb=YB+19.4;yf=YF-19.05
        outside=[(a,YB),(x,YB),(b,YB),(b,y),(b,YF),(x,YF),(a,YF),(a,y)]
        inside=[(x-4.22,yb+3.15),(x,yb),(x+4.22,yb+3.15),(x+4.67,y),
                (x+4.22,yf-3.15),(x,yf),(x-4.22,yf-3.15),(x-4.67,y)]
        o=[[vertex(x,y,l) for x,y in outside] for l in (0,1)]
        q=[[vertex(x,y,l) for x,y in inside] for l in (0,1)]
        for j in range(8):
            k=(j+1)%8
            for l in (0,1):f.append((o[l][j],o[l][k],q[l][k],q[l][j]))
            f.append((q[0][j],q[0][k],q[1][k],q[1][j]))
            outside_wall=j in (0,1,4,5) or (i==0 and j in (6,7)) or (i==NSLOT-1 and j in (2,3))
            if outside_wall:f.append((o[0][j],o[0][k],o[1][k],o[1][j]))
    u=[[(.5+v[i][0]/1009.,v[i][1]/141.) for i in p] for p in f]
    return v,f,u

def enclose(c,ms):
    shell,trim,core,dark,brass,steel=ms
    part(c,GNAME,vent_cell(),trim)
    for tag,sg in (("L",-1.),("R",1.)):
        a,b=sorted((sg*497.,sg*507.))
        p=rounded(22.4,138.1,106.8,567.,14.4)
        yz(c,tag+"_detachable_rolled_end_cap",p,a,b,shell)
        a,b=sorted((sg*485.,sg*497.8))
        ip=rounded(24.1,136.4,111.,563.6,13.3)
        inner=rounded(27.3,133.7,115.,558.9,12.2)
        face_ring(c,tag+"_inner_end_cap_return_flange",ip,inner,a,b,trim,lambda y,z,x:(x,y,z))
    for tag,y in (("back",22.5),("front",136.8)):
        yz(c,tag+"_grille_retaining_fold",rounded(y-1.3,y+1.3,553.6,567.9,.78),-502.,502.,trim)

def y_cyl(c,n,x,z,y0,y1,r,m,sides=40):
    return part(c,n,blank(circle(x,z,r,sides),flat(y0),flat(y1)),m,lambda a,b,y:(a,y,b))

def mounts(c,ms):
    shell,trim,core,dark,brass,steel=ms
    for tag,x in (("L",-321.),("R",321.)):
        xz(c,tag+"_wall_mount_elongated_stanchion",rounded(x-22.,x+22.,163.6,534.,11.3),.85,7.1,dark)
        for name,z in (("upper",502.),("lower",189.)):
            y_cyl(c,tag+"_"+name+"_stanchion_fastener_cap",x,z,6.9,10.1,7.3,steel,12)
            yz(c,tag+"_"+name+"_folded_panel_hook",
               [(6.9,z-6.9),(24.4,z-6.9),(28.1,z-3.1),(31.9,z+10.2),(37.8,z+10.2),
                (33.,z-9.8),(28.5,z-15.3),(6.9,z-15.3)],x-15.,x+15.,trim)
            xz(c,tag+"_"+name+"_contact_pad",rounded(x-13.2,x+13.2,z-2.,z+9.,3.2),27.1,33.1,dark)

def zring(c,n,x,y,z0,z1,outer,inner,m,sides=56):
    return part(c,n,annulus(x,y,outer,inner,z0,z1,sides),m)

def ports(c,ms):
    shell,trim,core,dark,brass,steel=ms
    for n,x in (("Supply",366.),("Return",436.)):
        zring(c,n+"_hollow_socket_collar",x,116.,89.4,118.1,13.2,7.1,trim)
        zring(c,n+"_separate_hex_bonnet",x,116.,79.8,94.4,15.1,8.05,brass,12)
        zring(c,n+"_taper_adapter_ferrule",x,116.,65.8,82.3,10.7,7.4,steel)
        zring(c,n+"_visible_short_pipe_stub",x,116.,52.2,70.,8.85,6.6,brass)
    header(c,"Right_top_bleed_body_open_bezel",503.4,514.9,46.3,530.2,9.4,3.57,brass)
    yz(c,"Right_recessed_bleed_square",rounded(44.49,48.11,528.4,532.,.26),510.15,514.4,steel)

def finish_materials():
    return (mat("H037 Cocoa rose • satin enamel",.474,(.305,.151,.108),.27)[0],
            mat("H037 Toasted chestnut • edge plenum enamel",.444,(.198,.103,.082),.31)[0],
            mat("H037 Smoked brown • exposed folded steel",.526,(.141,.104,.095),.44)[0],
            mat("H037 Coffee graphite • hidden isolates",.786,(.064,.053,.047))[0],
            mat("H037 Brushed warm brass • visible fittings",.376,(.439,.263,.128),.67)[0],
            mat("H037 Soft nickel • plug and covers",.357,(.291,.279,.251),.62)[0])

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H037 Ember Bay • compact double hydronic wall radiator",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original visualization only; no hydrostatic, thermal or mounting claim."
    ms=finish_materials()
    jackets(collection("01 • Independent paired jackets and hidden headers",c),ms)
    bank(collection("02 • Two banks of folded sheet fins",c),ms)
    enclose(collection("03 • Detachable vent and end covers",c),ms)
    mounts(collection("04 • Wall hooks and isolation pads",c),ms)
    ports(collection("05 • Two low flow unions and bleed cover",c),ms)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=200.):
    inv=o.matrix_world.inverted()
    ok,loc,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    if ok:return tuple(1000.*x for x in o.matrix_world@loc)
    return None

def extreme(o,i,fn):
    return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    meshrows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((f.calc_area() for f in bm.faces),default=0.)
            if bad or not o.data.uv_layers or vol<=0 or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min area={amin}, UV={len(o.data.uv_layers)}")
            meshrows.append((n,raw,bad,round(vol,12)))
        finally:bm.free()
    grille=obs[GNAME];w=(XR-XL)/NSLOT
    for j in range(NSLOT):
        x=XL+(j+.5)*w
        for y in (57.,80.,108.):
            if cast(grille,(x,y,620.),(0,0,-1),110.) is not None:raise ValueError(f"blocked convection slot {j}")
        p=cast(grille,(x+8.,80.,620.),(0,0,-1),100.)
        if p is None:raise ValueError("missing true web beside aperture")
        close(p[2],crown(80.),.73,"pressed grille web height")
    front=obs[PANELS[0]]
    hi=cast(front,(0.,163.,333.),(0,-1,0))[1]
    low=cast(front,(15.2,163.,333.),(0,-1,0))[1]
    if hi-low<4.9:raise ValueError("front press flutes must be true geometry")
    close(hi,stamp_y(0,0.,333.),.14,"raised radiator jacket")
    back_rows=[obs[f"B_folded_convector_break_{i+1:02d}"] for i in range(NFIN)]
    front_rows=[obs[f"F_folded_convector_break_{i+1:02d}"] for i in range(NFIN)]
    gap=min(extreme(o,1,min) for o in front_rows)-max(extreme(o,1,max) for o in back_rows)
    close(gap,13.18,.1,"real free convection lane between both core banks")
    for x,n in ((366.,"Supply"),(436.,"Return")):
        o=obs[n+"_visible_short_pipe_stub"]
        if cast(o,(x,116.,40.),(0,0,1),60.) is not None or cast(o,(x+7.6,116.,40.),(0,0,1),60.) is None:
            raise ValueError(f"{n} stub is not a separate open tube")
    return {"format":label,"passed":True,"parts":meshrows,"grille_openings":NSLOT,"bank_fins":[NFIN,NFIN],
            "interbank_free_mm":round(gap,3),"real_flute_height_mm":round(hi-low,3)}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=6:
            raise ValueError("independent geometry or material split missing")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UVs missing on exported GLB")
        d["glb_materials"]=len(q["materials"])
    print("H037 QA "+json.dumps(d),flush=True)

def stage(sc,placed):
    c=collection("Photo only • smoked denim plaster and limestone sill",sc.collection)
    wall,_=mat("Photo only • cool umber-blue limewash",.863,(.104,.129,.136))
    floor,_=mat("Photo only • gray sand limestone",.807,(.187,.176,.152))
    coat_rect(c,"Photo limewash wall",-1790.,1790.,-80.,-.84,-73.,1660.,wall,r=9.6,ed=0.)
    coat_rect(c,"Photo matte floor",-2200.,2200.,-160.,2200.,-60.,-.41,floor,r=14.5,ed=0.)
    if not placed:return
    timber,_=mat("Photo only • ebonized wood trim",.738,(.096,.079,.067))
    coat_rect(c,"Photo low wall toe",-1430.,1430.,-.91,12.2,-.4,39.,timber,r=4.1,ed=.41)
    coat_rect(c,"Photo high warm sill",-768.,768.,.1,138.,758.,813.,timber,r=6.0,ed=.28)
    chalk,_=mat("Photo only • soft olive gray window glass",.351,(.126,.146,.137),.47)
    coat_rect(c,"Photo upper dim glass panel",-707.,707.,.31,12.,813.,1370.,chalk,r=4.15,ed=0.)
    for x in (-711.,0.,711.):
        coat_rect(c,"Photo charcoal stained sill uprights",x-19.5,x+19.5,.6,29.,803.,1394.,timber,r=3.5,ed=.31)
    brass,_=mat("Photo only • muted copper pipe below unions",.471,(.271,.161,.091),.56)
    for x in (366.,436.):
        zring(c,"Photo cropped wall system tube",x,116.,-.36,53.8,7.85,5.5,brass)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    stage(sc,a.view=="installed")
    if a.view=="service":
        v=sc.objects[GNAME];v.location.z+=.104
        v.rotation_euler.x=-.18
        v.location.y-=.006
        bpy.context.view_layer.update()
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
    sc.view_settings.exposure=-1.31
    sc.world=bpy.data.worlds.new("Photo only • low warm interior ambient");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.514,.561,.603,1.)
    bg.inputs["Strength"].default_value=.33
    for label,pos,watts,width,height,color,focus in (
        ("Warm raking key",(-.803,.78,.935),73.,.64,.73,(1.,.883,.756),(-.098,.107,.339)),
        ("Softer bronze-side fill",(.681,.754,.545),23.,.42,.56,(.889,.936,1.),(.232,.097,.308)),
        ("Edges and mesh strip",(.163,.329,1.015),21.,.73,.14,(1.,.935,.85),(.17,.09,.53))):
        bpy.ops.object.light_add(type="AREA",location=pos);l=bpy.context.object
        l.name="Photo only • "+label;l.data.energy=watts;l.data.shape="RECTANGLE"
        l.data.size=width;l.data.size_y=height;l.data.color=color;aim(l,focus)
    if a.view=="hero":loc,focus,zoom=(.435,1.243,.72),(0.,.091,.319),1.224
    elif a.view=="installed":loc,focus,zoom=(.485,1.56,.841),(0.,.085,.433),1.51
    elif a.view=="service":loc,focus,zoom=(.528,.782,1.36),(.099,.089,.536),1.019
    else:loc,focus,zoom=(.744,.705,.648),(.397,.085,.505),.471
    bpy.ops.object.camera_add(location=loc);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
