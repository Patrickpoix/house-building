"""H046 • Drift Lark, original decorative six-tube hanging wind chime.
Functional typology references, not a replica or a tuning specification:
https://chimes.com/pages/anatomy-of-the-chime
https://www.musicofspheres.com/learn-more/product-information/
Visual swing demonstration only, not tested acoustics, structural mounting or weather ratings.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,material_beech
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle
from h009_city_stroller import pipe

ID="H046"
REFS=("https://chimes.com/pages/anatomy-of-the-chime","https://www.musicofspheres.com/learn-more/product-information/")
AH=math.radians(13.)
ROOTZ=516.8
CZ=334.2
RC=33.8
RING=58.7
PAT=(("One",488.6,308.1,15.48),("Two",478.2,286.9,15.8),("Three",485.7,263.2,15.46),
     ("Four",472.1,249.3,14.73),("Five",491.05,229.1,14.5),("Six",482.7,202.8,14.18))
N=96
CROWN="Wooden_crown_with_twelve_true_cord_passages"
HANG="True_bore_bridge_hanging_ring"
KNOCK="Annular_solid_hardwood_striker"
LEAF="Shallow_hammered_bronze_windcatcher_and_through_eye"
GROUP="03 • Live clapper link and breeze catcher"
FAMILY="H046 Warm Hardwood "
EXPECTED=40
TARGET=0

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","strike","suspension","leaf","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep revision under local Studio")
    return a

def place(r,t):return r*math.cos(t),r*math.sin(t)

def ringmesh(x,y,rows,cycle=True,n=112):
    v=[(x+r*math.cos(math.tau*i/n),y+r*math.sin(math.tau*i/n),z) for r,z in rows for i in range(n)]
    f=[]
    if not cycle:f.append(tuple(range(n-1,-1,-1)))
    for j in range(len(rows) if cycle else len(rows)-1):
        a=j*n;b=((j+1)%len(rows))*n
        for i in range(n):
            k=(i+1)%n;f.append((a+i,a+k,b+k,b+i))
    if not cycle:f.append(tuple(range((len(rows)-1)*n,len(rows)*n)))
    uv=[[(.5+v[i][0]/169.,.5+v[i][1]/166.+v[i][2]/807.) for i in p] for p in f]
    return v,f,uv

def piece(c,n,q,m,pose=lambda x,y,z:(x,y,z)):
    v,f,u=q
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def topper():
    # Sector O-grid; open axial hole plus 12 small passage bores in the hardwood.
    n=72;S=6;K=12
    ang=[AH+math.tau*j/n for j in range(n)]
    outer=[place(77.3+1.7*math.cos(6.*(t-AH)),t) for t in ang]
    inner=[place(3.12,t) for t in ang]
    mid=[place(35.4,ang[S*i]) for i in range(K)]
    xy=outer+inner+mid;cc=[];holes=[]
    for i in range(K):
        a=i*S;b=(i+1)*S
        rim=[j%n for j in range(a,b+1)]+[2*n+(i+1)%K]+[n+j%n for j in range(b,a-1,-1)]+[2*n+i]
        t=AH+(i+.5)*math.tau/K
        ex,ey=place(62.4,t);holes.append((ex,ey))
        qi=[]
        for j in rim:
            X,Y=xy[j];t=math.atan2(Y-ey,X-ex);q,r=place(1.98,t)
            qi.append(len(xy));xy.append((ex+q,ey+r))
        cc.append((rim,qi))
    k=len(xy);v=[(x,y,z) for z in (508.2,524.9) for x,y in xy]
    f=[]
    for p,q in cc:
        for i in range(len(p)):
            j=(i+1)%len(p)
            for layer in (0,k):f.append((layer+p[i],layer+p[j],layer+q[j],layer+q[i]))
            f.append((q[i],q[j],q[j]+k,q[i]+k))
    for b in (0,n):
        for i in range(n):
            j=(i+1)%n
            f.append((i+b,j+b,j+b+k,i+b+k))
    uv=[[(.5+v[i][0]/163.,.5+v[i][1]/166.) for i in p] for p in f]
    return v,f,uv,holes

def tubeinfo(i):
    tag,top,L,r=PAT[i]
    theta=AH+math.tau*i/len(PAT);x,y=place(RING,theta);eye_angle=theta+math.pi*.5
    return tag,x,y,theta,eye_angle,top,top-L,r,top-.224*L

def tone_mesh(i):
    # A real rolled tube with two transverse suspension eyes and opposed open mouths.
    name,x,y,t,ph,zt,zb,r,zh=tubeinfo(i)
    depth=1.28
    rows=((zb,r-.17,r-depth+.11),(zb+.28,r,r-depth),(zb+1.06,r,r-depth),
          (zh-2.34,r,r-depth),(zh-1.51,r,r-depth),(zh+1.51,r,r-depth),(zh+2.34,r,r-depth),
          (zt-1.12,r,r-depth),(zt-.31,r,r-depth),(zt,r-.16,r-depth+.13))
    coords=[]
    for k,(z,ro,ri) in enumerate(rows):
        coords.append([[(*tuple(a+b for a,b in zip((x,y),place(rr,ph+math.tau*j/N))),z) for j in range(N)]
                       for rr in (ro,ri)])
    mp={};V=[];F=[];U=[];edge={}
    def vt(side,k,j):
        k1=(side,k,j%N)
        if k1 not in mp:
            mp[k1]=len(V);V.append(coords[k][side][j%N])
        return mp[k1]
    def empty(k,j):
        d=min((j+.5)%48.,48.-(j+.5)%48.)
        return (k==4 and d<2.62) or (k in (3,5) and d<1.65)
    for k in range(len(rows)-1):
        for j in range(N):
            if empty(k,j):continue
            points=((k,j),(k,j+1),(k+1,j+1),(k+1,j))
            for s in (0,1):
                F.append(tuple(vt(s,b,a) for b,a in points))
                U.append(((j/N,rows[k][0]/482.),((j+1)/N,rows[k][0]/482.),
                          ((j+1)/N,rows[k+1][0]/482.),(j/N,rows[k+1][0]/482.)))
            keys=tuple((k,j%N) for k,j in points)
            for a,b in zip(keys,keys[1:]+keys[:1]):
                e=tuple(sorted((a,b)));edge[e]=edge.get(e,0)+1
    main=len(F)
    for (a,b),v in edge.items():
        if v==1:
            F.append((vt(0,*a),vt(0,*b),vt(1,*b),vt(1,*a)))
            U.append(((.16,0.),(.84,0.),(.84,1.),(.16,1.)))
    return V,F,U,main

def unite(chunks):
    v=[];f=[];u=[]
    for vv,ff,uu in chunks:
        a=len(v);v.extend(vv);f.extend(tuple(i+a for i in row) for row in ff);u.extend(uu)
    return v,f,u

def support(c,m):
    wood,bronze,metal,gold,cord,leafm,gun=m
    v,f,uv,holes=topper()
    piece(c,CROWN,(v,f,uv),wood)
    caps=[]
    for x,y in holes:
        caps.append(ringmesh(x,y,((1.22,524.40),(2.53,524.95),(2.63,525.62),(2.28,526.43),(1.56,526.76)),False,32))
    caps.append(ringmesh(0.,0.,((1.17,524.51),(3.73,524.96),(4.02,525.78),(3.78,526.69),(2.26,527.11)),False,40))
    piece(c,"Thirteen_crown_passage_cord_stopper_knots",unite(caps),cord)
    piece(c,"Under_crown_burnished_brass_shallow_rain_rim",
          ringmesh(0.,0.,((73.5,506.65),(74.18,507.25),(74.18,509.04),(73.4,509.39),
                           (70.23,509.39),(70.04,508.82),(70.04,506.65))),bronze)
    q=annulus(0.,590.62,11.64,8.34,-1.75,1.75,80)
    piece(c,HANG,q,gold,lambda x,z,y:(x,y,z))
    piece(c,"Three_cord_captive_hanger_join_bead",
          ringmesh(0.,0.,((3.9,568.58),(5.81,569.5),(6.13,571.31),(5.59,574.12),(3.71,576.05)),False,64),bronze)
    for i in range(3):
        t=AH+math.tau*i/3;px,py=place(49.4,t);tag=f"Top_{i+1}"
        piece(c,tag+"_threaded_eye_base",ringmesh(px,py,((3.34,522.5),(3.5,524.45),(3.6,525.45),(3.,526.31)),False,56),metal)
        q=annulus(0.,530.6,5.48,3.12,-1.25,1.25,56)
        piece(c,tag+"_solid_eye_with_actual_open_link",
              q,bronze,lambda x,z,y:(px+math.cos(t)*x-math.sin(t)*y,py+math.sin(t)*x+math.cos(t)*y,z))
        path=[(px,py,530.54),(px*.962,py*.962,534.8),(px*.83,py*.83,539.8),
              (px*.21,py*.21,565.7),(px*.044,py*.044,572.4),
              (px*.014,py*.014,580.58)]
        pipe(c,tag+"_individual_suspension_braid",path,.88,cord,True,reference=(.3,.47,.81))

def tones(c,m):
    wood,bronze,metal,gold,cord,leafm,gun=m
    knots=[]
    for i in range(len(PAT)):
        tag,x,y,t,ph,zt,zb,r,zh=tubeinfo(i)
        v,f,uv,k=tone_mesh(i)
        o=piece(c,tag+"_open_resonator_with_lateral_eyes",(v,f,uv),bronze if i in (0,3,4) else metal)
        for p in o.data.polygons:p.use_smooth=p.index<k
        o["independent_nominal_tube_length_mm"]=round(zt-zb,2)
        for s,n in ((1.,"A"),(-1.,"B")):
            a=ph if s>0 else ph+math.pi
            dx,dy=place(1.,a)
            qx,qy=place(62.4,t+s*math.tau/24)
            # Explicit eased elbow and upper span, avoiding Catmull overshoot
            # between the tiny through-eye steps and the long vertical section.
            bend=((-3.6,-.12),(-1.21,0.),(.29,.16),(1.29,.70),(1.99,1.65),(2.41,3.55),(2.55,6.72))
            points=[(x+dx*(r+rr),y+dy*(r+rr),zh+z0) for rr,z0 in bend]
            for j in range(1,19):
                f=j/18.;rr=r+2.55+.37*math.sin(math.pi*f)**2
                points.append((x+dx*rr,y+dy*rr,zh+6.72+(zt+3.17-zh-6.72)*f))
            ax,ay,az=points[-1]
            for j in range(1,10):
                f=j/9.;v=f*f*(3.-2.*f)
                points.append((ax+(qx-ax)*v,ay+(qy-ay)*v,az+(507.1-az)*f))
            points.extend(((qx,qy,523.42),(qx,qy,525.26)))
            pipe(c,tag+"_"+n+"_actual_through_eye_suspension_cord",points,.746,cord,False,reference=(.28,.39,.87))
            vv,ff,uu=ringmesh(0.,0.,((1.05,-4.34),(2.14,-3.77),(2.46,-2.89),(2.17,-2.14),(1.64,-1.41)),False,28)
            xyz=[(x+dx*(r+w)-dy*u,y+dy*(r+w)+dx*u,zh+v) for u,v,w in vv]
            knots.append((xyz,ff,uu))
    piece(c,"Twelve_braided_inside_tube_cord_stop_knots",unite(knots),cord)

def leaf_mesh():
    n=104;outer=[];inner=[];cx,cz=0.,105.3
    for i in range(n):
        a=math.tau*i/n
        x=24.9*math.sin(a)*(1.-.234*math.cos(a))+.68*(1.-math.cos(a))
        z=74.9+43.7*math.cos(a)
        t=math.atan2(z-cz,x-cx)
        outer.append((x,z));inner.append((cx+2.52*math.cos(t),cz+2.52*math.sin(t)))
    def rise(x,z):return .00178*x*x+.054*(z-74.9)+.0023*x*(z-72.)
    v=[(x,rise(x,z)+d,z) for p,d in ((outer,-.66),(outer,.66),(inner,.66),(inner,-.66)) for x,z in p]
    f=[]
    for k in range(4):
        a=k*n;b=((k+1)%4)*n
        for i in range(n):
            j=(i+1)%n;f.append((a+i,a+j,b+j,b+i))
    u=[[(.5+v[i][0]/52.,(v[i][2]-31.)/94.) for i in p] for p in f]
    return v,f,u

def pendulum(c,m):
    wood,bronze,metal,gold,cord,leafm,gun=m
    pipe(c,"Continuous_dark_upper_striker_cord",[(0.,0.,525.25),(0.,0.,501.),(0.,0.,410.2),(0.,0.,351.6),(0.,0.,331.4)],
         1.02,cord,False)
    pipe(c,"Dark_lower_windcatcher_cord",[(0.,0.,336.3),(0.,0.,321.5),(0.,0.,203.1),(0.,0.,140.6),
                                        (0.,0.,113.1),(0.,2.67,106.18),(0.,2.67,104.26)],
         .97,cord,False,reference=(1.,0.,0.))
    piece(c,KNOCK,ringmesh(0.,0.,((28.62,329.8),(31.42,330.67),(33.12,331.91),(33.8,333.7),
                                (33.8,334.62),(33.59,335.58),(31.42,337.39),(26.62,338.41),
                                (1.29,338.41),(1.29,329.8))),wood)
    q=annulus(0.,0.,4.06,1.27,338.26,340.59,60)
    piece(c,"Independent_smoky_bronze_striker_cord_collet",q,bronze)
    q=annulus(0.,105.3,3.51,2.48,1.31,3.18,56)
    piece(c,"Windcatcher_burnished_through_eye_collar",q,gold,lambda x,z,y:(x,y,z))
    piece(c,LEAF,leaf_mesh(),leafm)
    ps=[(-2.71,-.7,43.7),(-1.76,.55,64.1),(-.9,1.29,83.1),(-.16,2.47,99.8)]
    pipe(c,"Single_raised_leaf_spine_highlight",ps,.496,gold,True)

def swing():
    n,x,y,t,ph,zt,zb,r,z=tubeinfo(TARGET)
    arm=ROOTZ-CZ-0.03
    aim=RING-r
    lo,hi=0.,math.radians(12.)
    for i in range(42):
        a=(lo+hi)*.5
        extent=arm*math.sin(a)+RC*math.cos(a)
        if extent<aim:lo=a
        else:hi=a
    a=(lo+hi)*.5
    return t,a,aim,arm*math.sin(a)+RC*math.cos(a)

def materials(out):
    wood=material_beech(out);wood.name="H046 Warm oiled ash • crown and striker"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech "):im.name=im.name.replace("H002 Beech ",FAMILY)
    return (wood,mat("H046 Tobacco bronze • resonator or keeper",.402,(.269,.163,.094),.66)[0],
            mat("H046 Deep smoked bronze • satin resonator",.413,(.162,.109,.074),.64)[0],
            mat("H046 Warm bright hardware • muted brass",.388,(.363,.244,.147),.70)[0],
            mat("H046 Umber cord fibers",.794,(.118,.077,.056))[0],
            mat("H046 Deep copper leaf • hammered broad face",.433,(.267,.127,.087),.56)[0],
            mat("H046 Soft dark isolator",.75,(.057,.043,.039))[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H046 Drift Lark • open tubular hanging wind chime",sc.collection)
    c["references"]=list(REFS);c["scope"]="Visually suspended decorative tubes with geometrically valid striker contact, not acoustically qualified."
    m=materials(a.out)
    support(collection("01 • Oiled crown and braided multipoint hang",c),m)
    tones(collection("02 • Six open sound tubes with actual side eyes",c),m)
    pendulum(collection(GROUP,c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,limit=55.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=limit/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None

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
            if bad or vol<=0. or not o.data.uv_layers or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n.endswith("_open_resonator_with_lateral_eyes") and e!=-4:raise ValueError("missing axial pore or two transverse suspension eyes")
            if n==CROWN and e!=-24:raise ValueError("missing twelve cords or open center")
            stats.append((n,raw,bad,round(vol,14),e))
        finally:bm.free()
    lens=obs[CROWN]
    for x,y in topper()[3]+[(0.,0.)]:
        if cast(lens,(x,y,537.),(0,0,-1),40.) is not None:raise ValueError("crown cord route obstructed")
    lengths=[]
    for i in range(len(PAT)):
        tag,x,y,t,ph,zt,zb,r,zh=tubeinfo(i)
        o=obs[tag+"_open_resonator_with_lateral_eyes"]
        if cast(o,(x,y,zt+8.),(0,0,-1),zt-zb+18.) is not None:raise ValueError("hollow axial bore blocked")
        for a in (ph,ph+math.pi):
            u,v=place(1.,a)
            if cast(o,(x+u*(r+7.),y+v*(r+7.),zh),(-u,-v,0.),17.) is not None:
                raise ValueError("blocked tube suspension eye")
            if cast(o,(x+u*(r+7.),y+v*(r+7.),zh+6.15),(-u,-v,0.),15.) is None:
                raise ValueError("tube wall missing adjacent to hole")
        lengths.append(round(zt-zb,2))
    if cast(obs[LEAF],(0.,21.,105.3),(0,-1,0),39.) is not None:raise ValueError("windcatcher attachment hole obstructed")
    col,arc,need,at=swing()
    close(need,at,.001,"kinematically valid striker contact")
    if not 2.4<math.degrees(arc)<5.4:raise ValueError("implausible swing witness")
    return {"format":label,"passed":True,"parts":stats,"real_open_tube_lengths_mm":lengths,
            "swing_neutral_gap_mm":round(need-RC,3),"contact_demo_angle_degrees":round(math.degrees(arc),4)}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        im=[i for i in bpy.data.images if i.name.startswith(FAMILY)]
        if len(im)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in im):
            raise ValueError("three native 2K hardwood maps must be packed")
        d["native_packed_2K_hardwood"]=len(im)
    else:
        g=a.out/(ID+".glb")
        with g.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=g.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(f.read(k))
        im=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(im)<3 or any("bufferView" not in v for v in im):
            raise ValueError("GLB geometry or embedded packed map count missing")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("valid UVs required in GLB")
        d["glb_embedded_maps"]=len(im)
    print("H046 QA "+json.dumps(d),flush=True)

def stage(sc,view):
    c=collection("Photo only • softly smoked teal under a warm porch eave",sc.collection)
    neutral,_=mat("Photo only • shaded muted sage plaster",.856,(.101,.143,.140))
    warm,_=mat("Photo only • warm timber eave",.763,(.196,.141,.103))
    coat_rect(c,"Photo raised dark porch backdrop",-562.,562.,-351.,-325.,-204.,891.,neutral,r=14.1,ed=0.)
    if view in ("installed","hero","suspension"):
        if view=="installed":
            coat_rect(c,"Photo underside warm timber crossbar",-500.,500.,-333.,100.,620.,678.,warm,r=7.3,ed=0.)
        g,_=mat("Photo only • warm umber support hook",.49,(.219,.149,.088),.54)
        pipe(c,"Photo only decorative hanger witness",[(0.,-.25,636.),(0.,-.25,606.7),(0.,.1,601.4),(0.,3.49,596.4),
                                                       (0.,7.2,595.0),(0.,12.1,595.3)],
             1.84,g,True,reference=(1,0,0))

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view=="strike" and a.format!="blend":raise ValueError("posed striker close-up requires native assembly names")
    load(a);sc=bpy.context.scene;stage(sc,a.view)
    if a.view=="strike":
        th,arc,aimdist,at=swing();axis=Vector((math.sin(th),-math.cos(th),0.))
        p=Vector((0.,0.,ROOTZ*.001));m=Matrix.Translation(p)@Matrix.Rotation(arc,4,axis)@Matrix.Translation(-p)
        for o in bpy.data.collections[GROUP].all_objects:o.matrix_world=m@o.matrix_world
        bpy.context.view_layer.update()
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        q=bpy.context.preferences.addons["cycles"].preferences;q.compute_device_type="OPTIX";q.refresh_devices()
        if not any(d.type=="OPTIX" for d in q.devices):raise RuntimeError("OptiX unavailable")
        for d in q.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.16 if a.view in ("hero","installed") else .82))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.19
    sc.world=bpy.data.worlds.new("Photo only • shaded porch bounced light");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.524,.582,.611,1.)
    bg.inputs["Strength"].default_value=.37
    for label,p,watts,w,h,col,look in (
        ("Warm vertical strip on tube",(-.293,.407,.478),17.5,.117,.553,(1.,.848,.704),(.0,.0,.339)),
        ("Neutral cool long highlight",(.267,.245,.399),10.5,.119,.478,(.854,.937,1.),(.018,.005,.284)),
        ("Crown softedge light",(.019,-.161,.651),9.7,.225,.199,(1.,.929,.805),(0.,0.,.461)),
        ("Small warm leaf glint",(.063,.193,.142),2.45,.119,.139,(1.,.901,.768),(0.,.0,.078))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object;l.name="Photo only • "+label
        l.data.energy=watts;l.data.shape="RECTANGLE";l.data.size=w;l.data.size_y=h;l.data.color=col;aim(l,look)
    if a.view=="hero":pos,look,zoom=(.359,.481,.371),(0.,.011,.304),.563
    elif a.view=="installed":pos,look,zoom=(.388,.618,.383),(0.,.012,.337),.642
    elif a.view=="suspension":pos,look,zoom=(.235,.319,.604),(0.,0.,.511),.275
    elif a.view=="strike":pos,look,zoom=(.099,.322,.429),(.027,.007,.336),.178
    else:pos,look,zoom=(.067,.261,.122),(0.,.0,.075),.131
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0006;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
