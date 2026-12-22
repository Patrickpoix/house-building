"""H061 • Loden Bath original manual two-roller record washing basin.
Functional precedents, no replicas, cleansing formulas, performance or procedure:
https://www.project-audio.com/en/product/spin-clean/
https://www.knosti.de/en/products/disco-antistat-schallplatten-waschgerat
Open vessel and actual paired edge rollers with opposing soft brush arrays;
the upright vinyl and simple fill plane exist only as photographic geometry.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h038_loam_room_thermostat import skin

ID="H061"
REFS=("https://www.project-audio.com/en/product/spin-clean/",
      "https://www.knosti.de/en/products/disco-antistat-schallplatten-waschgerat")
TUB="Integral_deep_open_wash_basin_and_smooth_rolled_lip"
RS=13.32
ROLLER_Z=57.4
ROLLER_X=118.5
DISC_R=150.81
DISC_Z=ROLLER_Z+math.sqrt((DISC_R+RS)**2-ROLLER_X**2)
EXPECTED=31
BASIN=((148.7,41.2,18.4,8.91),(154.99,44.23,21.61,10.91),(159.7,48.71,24.37,15.42),
       (164.84,51.38,26.41,24.96),(168.71,54.81,28.42,42.85),(173.26,58.1,29.83,63.15),
       (175.17,59.77,30.21,74.32),(176.38,60.29,30.18,80.74),(175.27,59.6,30.25,84.44),
       (173.04,57.42,29.07,86.16),(170.59,54.42,27.93,86.29),(166.16,50.13,24.92,85.72),
       (164.86,49.08,24.82,83.88),(164.41,49.08,24.72,76.6),(162.82,47.52,24.01,66.42),
       (158.91,44.82,22.31,45.7),(154.8,42.44,20.61,30.3),(150.16,38.93,17.45,21.49),
       (145.11,33.31,15.94,17.26),(141.86,28.52,15.4,16.73))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","in_use","rollers","brushes","service","profile"),default="hero")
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

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*p) for p in v],f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return flatpart(c,n,rounded(x-w,x+w,y-h,y+h,r),a,b,m,frame)

def round_axis(c,n,p,xy,m,frame=None,loop=False,seg=112):
    v=[];f=[];uv=[]
    for rr0,z in p:
        for i in range(seg):
            a=i*math.tau/seg
            v.append((xy[0]+rr0*math.cos(a),xy[1]+rr0*math.sin(a),z))
    for j in range(len(p) if loop else len(p)-1):
        a=j*seg;b=(j+1)%len(p)*seg
        for i in range(seg):
            q=(i+1)%seg
            f.append((a+i,a+q,b+q,b+i))
            uv.append(((i/seg,j/len(p)),((i+1)/seg,j/len(p)),((i+1)/seg,(j+1)/len(p)),(i/seg,(j+1)/len(p))))
    h=len(f)
    if not loop:
        for face in (tuple(range(seg-1,-1,-1)),tuple(range((len(p)-1)*seg,len(p)*seg))):
            f.append(face);uv.append([(.5+(v[i][0]-xy[0])/350.,.5+(v[i][1]-xy[1])/350.) for i in face])
    o=geom(c,n,v,f,uv,m,frame)
    for p in o.data.polygons:p.use_smooth=p.index<h
    return o

def softened_pour(x,y,z):
    # A shallow integral widened end lip with a depressed side vertex;
    # there is no drain hole in the actual basin.
    q=max(0.,min(1.,(x-141.)/36.))
    if q<=0.:return x,y,z
    h=max(0.,min(1.,(z-72.)/14.29))
    return x+q*q*h*3.32,y,z-h*4.13*q*(1.-min(1.,abs(y)/36.))**2

def vessel(c,n,rows,m,fn=None):
    v=[];f=[];uv=[]
    for w,h,r,z in rows:
        v.extend((x,y,z) for x,y in rounded(-w,w,-h,h,r))
    k=len(v)//len(rows)
    for j in range(len(rows)-1):
        a=j*k;b=a+k
        for i in range(k):
            q=(i+1)%k
            f.append((a+i,a+q,b+q,b+i));uv.append(((i/k,j/len(rows)),((i+1)/k,j/len(rows)),
                         ((i+1)/k,(j+1)/len(rows)),(i/k,(j+1)/len(rows))))
    q=len(f)
    for a in (tuple(range(k-1,-1,-1)),tuple(range((len(rows)-1)*k,len(rows)*k))):
        f.append(a);uv.append([(.5+v[i][0]/391.,.5+v[i][1]/174.) for i in a])
    o=geom(c,n,v,f,uv,m,fn)
    for p in o.data.polygons:p.use_smooth=p.index<q
    return o

def materials():
    body=mat("H061 soft mineral loden green polymer basin",.564,(.153,.223,.176),.085)[0]
    plinth=mat("H061 charcoal warm graphite molded plinth",.603,(.079,.086,.071),.055)[0]
    copper=mat("H061 warm amber sienna side and grip accents",.415,(.339,.196,.116),.53)[0]
    steel=mat("H061 cool satin dark nickel roller axis",.453,(.327,.344,.312),.67)[0]
    rubber=mat("H061 olive-charcoal isolated edges and rollers",.688,(.096,.111,.083))[0]
    pads=mat("H061 muted cocoa maintenance brush backing",.735,(.145,.114,.077))[0]
    fiber=mat("H061 warm reed colored fine washing fibers",.803,(.392,.311,.178))[0]
    return body,plinth,copper,steel,rubber,pads,fiber

def bath(c,m):
    body,plinth,copper,steel,rubber,pads,fiber=m
    vessel(c,TUB,BASIN,body,softened_pour)
    vessel(c,"Low_independent_smoked_olive_support_plinth",
           ((143.15,37.33,18.31,3.47),(148.74,40.53,19.22,4.24),(153.52,44.02,20.26,7.62),
            (155.28,44.24,20.39,11.53),(152.82,43.46,20.15,13.63)),plinth)
    for x,y,n in ((-117.,-30.,"LF"),(-117.,30.,"LB"),(117.,-30.,"RF"),(117.,30.,"RB")):
        rr(c,n+"_individual_table_pad",x,y,13.86,7.21,4.03,0.,4.89,rubber)
    for y,n in ((-28.1,"Near"),(28.1,"Far")):
        # Optional hand reach is part of the bowl's continuous shape; these
        # decorative exterior bands are a coupled trim, not functional attachments.
        rr(c,n+"_flush_copper_tone_identity_chip",0.,54.,31.23,3.01,2.88,
           (54.71 if y>0 else -57.95),(57.95 if y>0 else -54.71),copper,xz)
    # Symmetric raised narrow resting marks in the open cavity, not ratings.
    rr(c,"Fine_raised_reference_strip_inside_bath",-15.8,47.71,28.21,1.55,1.33,54.11,56.2,copper)

def rollers(c,m):
    body,plinth,copper,steel,rubber,pads,fiber=m
    for s,n in ((-1.,"L"),(1.,"R")):
        x=s*ROLLER_X
        for sign,k in ((-1.,"Near"),(1.,"Far")):
            a,b=sorted((sign*13.08,sign*30.41))
            # Actual sleeve mounting bore through an independently removable cheek.
            v,f,uv=skin((x-14.13,x+14.13),((x,ROLLER_Z,3.48,3.48,3.48),),
                        a,b,(40.61,76.3),steps=17)
            geom(c,n+"_"+k+"_actual_removable_roller_bearing_cheek",v,f,uv,body,xz)
            rr(c,n+"_"+k+"_small_dark_framed_bearing_pad",x,sign*31.7,10.42,3.84,2.19,16.54,68.43,plinth)
        geom(c,n+"_real_individual_roller_axle",
             *blank(circle(x,ROLLER_Z,3.22,84),flat(-32.01),flat(32.01)),steel,xz)
        p=((5.83,-13.21),(13.0,-13.21),(15.13,-12.41),(16.04,-11.15),(16.6,-8.95),
           (16.56,-5.77),(15.93,-4.14),(14.29,-2.93),(13.33,-1.32),(RS,0.),
           (13.33,1.32),(14.29,2.93),(15.93,4.14),(16.56,5.77),(16.6,8.95),
           (16.04,11.15),(15.13,12.41),(13.0,13.21),(5.83,13.21),
           (3.35,11.31),(3.35,-11.31))
        round_axis(c,n+"_real_dual_flanged_spinning_contact_roller",p,(x,ROLLER_Z),rubber,xz,True)
        a,b=(-16.07,-12.61)
        q=annulus(x,ROLLER_Z,6.32,3.3,a,b,n=80)
        geom(c,n+"_visible_nickel_roller_bushing",*q,copper,xz)

def filaments(c,n,s,m):
    v=[];f=[];uv=[];N=8
    for iz in range(10):
        for ix in range(63):
            x=-68.2+ix*2.2+.28*math.sin(ix*1.11+iz*.63)
            z=31.13+iz*4.05+.39*math.cos(ix*.76+iz*1.71)
            r=.492+.13*math.cos(iz*.18+ix*1.993)
            d=.47*math.sin(ix*.336+iz*2.01)
            limit=1.025+.064*math.sin(ix*.21+iz*.37)
            rows=((11.51,r*.91,0.,0.),(9.88,r,0.,0.),
                  (4.13,r*.79,d*.67,.22),(limit,r*.51,d,-.15))
            k=len(v)
            for y,R,dx,dz in rows:
                for j in range(N):
                    a=j*math.tau/N
                    v.append((x+dx+R*math.cos(a),s*y,z+dz+R*math.sin(a)))
            for q in range(len(rows)-1):
                a0=k+q*N;b0=a0+N
                for i in range(N):
                    nur=(i+1)%N
                    f.append((a0+i,a0+nur,b0+nur,b0+i));uv.append(((i/N,q/4),((i+1)/N,q/4),
                                                        ((i+1)/N,(q+1)/4),(i/N,(q+1)/4)))
            for a0 in (tuple(range(k+N-1,k-1,-1)),tuple(range(k+(len(rows)-1)*N,k+len(rows)*N))):
                f.append(a0);uv.append([(.5+(v[j][0]-x)/12.,.5+(v[j][2]-z)/12.) for j in a0])
    o=geom(c,n,v,f,uv,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4

def brush(c,m):
    body,plinth,copper,steel,rubber,pads,fiber=m
    for s,n in ((-1.,"Near"),(1.,"Far")):
        a,b=sorted((s*10.97,s*17.06))
        rr(c,n+"_independent_removable_brush_backing",0.,50.3,73.34,24.31,6.59,a,b,pads,xz)
        rr(c,n+"_short_walnut_tone_lift_grip",0.,75.41,32.55,6.18,3.18,min(s*13.8,s*20.81),
           max(s*13.8,s*20.81),copper,xz)
        filaments(c,n+"_630_actual_soft_washing_bundle_tips",s,fiber)
    for sign,n in ((-1.,"Near"),(1.,"Far")):
        rr(c,n+"_fixed_molded_brush_carrier_guide",0.,sign*21.9,76.55,6.2,3.84,16.52,68.13,body)

def product(c,m):
    bath(collection("01 • Sculpted open near-green vinyl washer tub",c),m)
    rollers(collection("02 • Two actual independently rotating edge guides",c),m)
    brush(collection("03 • Physically opposed removable soft brush banks",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H061 Loden Bath • original dual-roller wet record washer",sc.collection)
    c["references"]=list(REFS);c["scope"]="Model of an actual deep tub, roller bearings and opposing brush geometries. No cleaning solution, instructions, cleaning performance or included record."
    product(c,materials());bpy.context.view_layer.update();verify("preflight")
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
        raise ValueError(f"{len(obs)} components vs {EXPECTED}. The disc and liquid demonstration never belong to the asset.")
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
            if n.endswith(("actual_removable_roller_bearing_cheek","flanged_spinning_contact_roller","roller_bushing")) and e!=0:
                raise ValueError(n+" expected actual axle opening")
            if n.endswith("630_actual_soft_washing_bundle_tips") and e!=2*630:
                raise ValueError(n+" expected 630 closed individual fibers")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    o=obs[TUB]
    for y in (-12.2,0.,13.4):
        p=cast(o,(.42,y,98.9),(0.,0.,-1.),99.)
        if p is None:raise ValueError("basin has no watertight-looking integral interior floor")
        close(p[2],16.73,.07,"actual empty tub interior, not a dark flat plate")
    q=cast(o,(.42,.13,-2.4),(0.,0.,1.),16.)
    if q is None:raise ValueError("basin floor missing on the underside")
    close(q[2],8.91,.055,"solid thickness beneath actual cavity")
    contact=[]
    for sign,n in ((-1.,"L"),(1.,"R")):
        x=sign*ROLLER_X
        d=(x/(DISC_R+RS),0.,(ROLLER_Z-DISC_Z)/(DISC_R+RS))
        r=cast(obs[n+"_real_dual_flanged_spinning_contact_roller"],(0.,0.,DISC_Z),d,173.)
        if r is None:raise ValueError("disc edge roller does not meet its witness")
        hit=math.dist((0.,0.,DISC_Z),r)
        close(hit,DISC_R,.075,"actual two-roller contact radius")
        for nn in (n+"_real_dual_flanged_spinning_contact_roller",n+"_Near_actual_removable_roller_bearing_cheek"):
            if cast(obs[nn],(x+.21,-36.51,ROLLER_Z+.31),(0.,1.,0.),76.) is not None:
                raise ValueError("actual roller or bearing passage blocked")
        if cast(obs[n+"_real_individual_roller_axle"],(x+.21,-36.51,ROLLER_Z+.31),(0.,1.,0.),76.) is None:
            raise ValueError("physical central roller axle missing")
        contact.append(round(hit,4))
    tips=[]
    for s,k in ((-1.,"Near"),(1.,"Far")):
        o=obs[k+"_630_actual_soft_washing_bundle_tips"]
        rad=min(s*1000.*(o.matrix_world@v.co).y for v in o.data.vertices)
        if not .95<rad<.98:raise ValueError("opposed tips must approach both faces without crossing witness")
        tips.append(rad)
    return {"format":label,"passed":True,"parts":rows,
            "actual_open_basin_floor_depth_mm":round(86.29-16.73,2),
            "paired_roller_contact_radii_mm":contact,
            "opposed_brush_tip_gap_mm":round(sum(tips),4),"photo_media_only":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB actual washer pieces and UV required")
        if any(x.get("name","").startswith("Photo only") for x in q.get("nodes",[])):
            raise ValueError("photo props are not part of the washer asset")
        d["glb_actual_grooved_edge_rollers_and_open_bath"]=True
    print("H061 QA "+json.dumps(d),flush=True)

def witness(c):
    # Generic visualization of disc fit. Not an independently delivered object or playable medium.
    vinyl,_=mat("Photo only graphite record silhouette",.36,(.071,.071,.067),.13)
    paper,_=mat("Photo only muted clay sample label",.794,(.345,.173,.108))
    band,_=mat("Photo only the faint disc edge catching light",.405,(.108,.109,.098),.03)
    radius=DISC_R
    xy=(0.,DISC_Z)
    round_axis(c,"Photo only geometry witness nominal media edge",((3.62,-.54),(5.1,-.95),
          (radius-1.3,-.95),(radius-.26,-.75),(radius,-.38),(radius,.38),
          (radius-.26,.75),(radius-1.3,.95),(5.1,.95),(3.62,.54)),xy,vinyl,xz,True,seg=144)
    for s,n in ((-1.,"front"),(1.,"back")):
        a,b=sorted((s*.963,s*1.012))
        geom(c,"Photo only original clay blank centerpiece label "+n,
             *annulus(0.,DISC_Z,44.3,4.15,a,b,n=92),paper,xz)
        for i in (0,1,2):
            ro=121.45+(i-1)*9.88;a,b=sorted((s*.949,s*.993))
            geom(c,"Photo only illustrated non-audio edge mark "+n+str(i),
                 *annulus(0.,DISC_Z,ro,ro-.21,a,b,n=128),band,xz)
    clear,b=mat("Photo only generic water geometry, no mixture or effect",.104,(.624,.745,.719))
    b.inputs["Transmission Weight"].default_value=.96;b.inputs["IOR"].default_value=1.333
    vessel(c,"Photo only lightly tinted demonstration fill",
           ((142.8,26.3,15.31,17.83),(147.8,34.41,16.7,21.55),(153.6,40.79,19.71,30.1),
            (155.92,42.26,20.7,40.31),(157.46,43.02,21.31,46.25),
            (155.6,41.72,20.78,46.29)),clear)

def stage(sc,view):
    c=collection("Photo only • shaded walnut listening tabletop",sc.collection)
    wall,_=mat("Photo only hazy indigo slate wall",.819,(.103,.147,.162))
    desk,_=mat("Photo only dark muted mineral countertop",.814,(.149,.153,.136))
    coat_rect(c,"Photo only moody slate wall",-757.,757.,-436.,-411.,-21.,752.,wall,r=8.03,ed=0.)
    coat_rect(c,"Photo only matte inset countertop",-807.,807.,-672.,631.,-25.,-.19,desk,r=9.67,ed=0.)
    if view=="in_use":witness(c)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="service":
        shift=Matrix.Translation(Vector((0.,-.048,.073)))
        for o in sc.objects:
            if o.name.startswith("Near_") and o.name.endswith(("removable_brush_backing","lift_grip","washing_bundle_tips")):
                o.matrix_world=shift@o.matrix_world
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.0 if a.view=="in_use" else .79))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.17
    sc.world=bpy.data.worlds.new("Photo only • dim mineral room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.444,.54,.589,1.)
    bg.inputs["Strength"].default_value=.33
    for label,p,w,ws,hs,col,look in (
        ("Large warm loden side key",(-.203,.263,.302),10.8,.121,.234,(1.,.872,.736),(0.,.009,.079)),
        ("Narrow cool rim from right",(.271,.141,.265),8.56,.089,.224,(.802,.917,1.),(.034,.002,.119)),
        ("Soft daylight off the disc",(-.166,-.164,.436),10.4,.142,.295,(1.,.946,.834),(0.,.011,.184)),
        ("Bath and brush grazing lift",(.062,.026,.253),4.09,.142,.092,(.938,.937,.881),(0.,.0,.04))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="in_use":pos,look,zoom=(.278,.544,.387),(.0,.004,.157),.455
    elif a.view=="rollers":pos,look,zoom=(.179,.111,.262),(.118,.004,.050),.151
    elif a.view=="brushes":pos,look,zoom=(.048,.059,.238),(.005,.003,.061),.204
    elif a.view=="service":pos,look,zoom=(.224,.406,.342),(.009,-.012,.061),.415
    elif a.view=="profile":pos,look,zoom=(.376,.255,.141),(.012,.0,.051),.437
    else:pos,look,zoom=(.192,.284,.321),(0.,.005,.057),.423
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
