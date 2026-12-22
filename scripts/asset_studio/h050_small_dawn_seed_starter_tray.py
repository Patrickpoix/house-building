"""H050 • Small Dawn, twelve-cell tabletop seed starter with a real adjustable clear dome.
Functional references (not replicated products):
https://www.burpee.com/products/superseed-seed-starting-tray-16-xl-cell-prod500861
https://www.epicgardening.com/products/epic-tray-6-cell-germination-dome-and-bottom-tray
Independent reservoir, removable carrier and cells, open drains and rotary vent.
Soil and sprouts are render witnesses only. No cultivation or material safety certification.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle
from h009_city_stroller import pipe
from h038_loam_room_thermostat import clip_corner,onhole
from h048_root_ledger_wall_propagation_rack import leaf

ID="H050"
REFS=("https://www.burpee.com/products/superseed-seed-starting-tray-16-xl-cell-prod500861",
      "https://www.epicgardening.com/products/epic-tray-6-cell-germination-dome-and-bottom-tray")
BASE="Open_reusable_bottom_water_collection_tray"
CARRIER="Independent_lift_out_12_open_cell_carrier"
DOME="True_thin_clear_humidity_shell_open_below"
FIXER="Fixed_vent_plate_4_recessed_through_apertures"
ROTOR="Quarter_field_rotating_vent_shutter"
CELL="Removable_seed_starter_cell_"
CUPS=tuple((60.*(i-1.5),60.*(j-1)) for j in range(3) for i in range(4))
EXPECTED=28
VENTR=16.74
LOWF=16.2
UF=18.84
HB=18.36
HI=16.55
DR=2.27

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","planted","stack","drain","vent"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("revision must remain under local Studio")
    return a

def mesh(c,n,data,m):
    return solid(n,*data,m,c,(0.,0.))

def ogrid(xB,yB,layers,holefn,steps=12,close_perimeter=True):
    """A planar two-skin grid sharing every cell edge, with real closed hole walls."""
    v=[];f=[];V={};bounds=set()
    def vid(x,y,i):
        key=(round(x,8),round(y,8),i)
        if key not in V:
            V[key]=len(v);v.append(layers[i](x,y))
        return V[key]
    for j,(y0,y1) in enumerate(zip(yB,yB[1:])):
        for i,(x0,x1) in enumerate(zip(xB,xB[1:])):
            outside=[];inner=[]
            for t in range(4*steps):
                p,s=divmod(t,steps);u=s/steps
                x,y=((x0+(x1-x0)*u,y0),(x1,y0+(y1-y0)*u),(x1-(x1-x0)*u,y1),(x0,y1-(y1-y0)*u))[p]
                if p==0 and j==0 or p==2 and j==len(yB)-2 or p==1 and i==len(xB)-2 or p==3 and i==0:
                    bounds.add((round(x,8),round(y,8)))
                outside.append((x,y))
                sx,sy=((2*u-1.,-1.),(1.,2*u-1.),(1.-2*u,1.),(-1.,1.-2*u))[p]
                ang=math.atan2(sy,sx)
                inner.append(holefn(i,j,ang))
            a=[[vid(x,y,k) for x,y in outside] for k in (0,1)]
            b=[[vid(x,y,k) for x,y in inner] for k in (0,1)]
            for p in range(len(outside)):
                q=(p+1)%len(outside);s=p//steps
                for k in (0,1):f.append((a[k][p],a[k][q],b[k][q],b[k][p]))
                f.append((b[0][p],b[0][q],b[1][q],b[1][p]))
                if close_perimeter and (s==0 and j==0 or s==2 and j==len(yB)-2 or s==1 and i==len(xB)-2 or s==3 and i==0):
                    f.append((a[0][p],a[0][q],a[1][q],a[1][p]))
    edge=sorted(bounds,key=lambda q:math.atan2(q[1],q[0]))
    return v,f,edge,V

def carrier_mesh():
    X=(-120.,-60.,0.,60.,120.);Y=(-90.,-30.,30.,90.)
    def layer(z):
        return lambda x,y:(*clip_corner(x,y,120.,90.,6.42),z)
    def inner(i,j,t):
        x=(X[i]+X[i+1])*.5;y=(Y[j]+Y[j+1])*.5
        return onhole(math.cos(t),math.sin(t),(x,y,25.11,25.11,5.0))
    v,f,edge,idx=ogrid(X,Y,(layer(58.91),layer(61.34)),inner)
    uv=[[(.5+v[i][0]/242.,.5+v[i][1]/183.) for i in p] for p in f]
    return v,f,uv

def cup_mesh(x,y):
    P=(-1.,0.,1.)
    def coord(u,v,w,r,z):
        return (*clip_corner(w*u,w*v,w,w,r),z)
    def inner(i,j,t):
        return (i-.5)*.94+DR/HI*math.cos(t),(j-.5)*.94+DR/HI*math.sin(t)
    v,f,edge,ref=ogrid(P,P,(lambda a,b:coord(a,b,HB,3.19,LOWF),
                             lambda a,b:coord(a,b,HI,2.58,UF)),inner,steps=10,close_perimeter=False)
    ring=[[ref[(a,b,0)] for a,b in edge]]
    rows=((18.93,3.42,16.86),(19.29,3.57,18.4),(19.64,3.69,21.43),(21.95,4.15,37.78),
          (24.78,4.78,57.84),(24.87,4.86,61.30),(26.04,5.2,61.64),
          (27.35,5.89,61.9),(27.50,6.0,62.43),(27.50,6.0,63.4),(26.38,5.66,64.27),
          (23.93,5.25,64.27),(22.88,4.67,63.64),(22.53,4.44,61.67),
          (22.52,4.35,59.83),(19.13,3.42,33.4),(17.08,2.78,20.42))
    for w,r,z in rows:
        start=len(v)
        ring.append(list(range(start,start+len(edge))))
        v.extend(coord(a,b,w,r,z) for a,b in edge)
    ring.append([ref[(a,b,1)] for a,b in edge])
    for a,b in zip(ring,ring[1:]):
        for j in range(len(a)):
            k=(j+1)%len(a)
            f.append((a[j],a[k],b[k],b[j]))
    v=[(u+x,v+y,z) for u,v,z in v]
    uv=[[(.5+(v[i][0]-x)/58.,.5+(v[i][1]-y)/59.+v[i][2]/198.) for i in p] for p in f]
    return v,f,uv

def rounded_rows(c,n,rows,m,cycle=False,N=36):
    series=[[(x,y,z) for x,y in rounded(-w,w,-h,h,r)] for w,h,r,z in rows]
    q=len(series[0]);v=[p for row in series for p in row];f=[]
    if not cycle:f.append(tuple(range(q-1,-1,-1)))
    for j in range(len(series) if cycle else len(series)-1):
        a=j*q;b=((j+1)%len(series))*q
        for i in range(q):
            k=(i+1)%q;f.append((a+i,a+k,b+k,b+i))
    if not cycle:f.append(tuple(range(len(v)-q,len(v))))
    uv=[[(.5+v[i][0]/277.,.5+v[i][1]/216.+v[i][2]/212.) for i in p] for p in f]
    o=mesh(c,n,(v,f,uv),m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def base(c,ms):
    clay,carrier,cups,smoke,clear,metal,pad=ms
    rows=((114.53,83.42,10.91,1.46),(123.61,91.27,13.03,1.45),(127.8,95.93,15.1,2.28),
          (130.71,98.38,16.31,4.4),(131.49,99.16,16.63,7.7),(131.68,99.53,16.54,12.15),
          (132.25,99.85,16.81,48.8),(133.65,101.07,16.95,53.3),(134.22,101.63,17.33,55.2),
          (134.55,101.93,17.33,57.49),(133.38,100.81,16.94,59.1),(126.2,95.4,14.6,59.19),
          (124.19,93.21,13.85,58.67),(123.78,92.77,13.48,46.44),(123.68,92.71,13.48,12.58),
          (122.89,92.09,13.18,8.45),(120.71,90.72,12.9,5.36),(114.39,83.79,10.74,5.22))
    rounded_rows(c,BASE,rows,clay)
    for a in (-1,1):
        y0,y1=sorted((a*86.3,a*95.88))
        coat_rect(c,("Rear" if a<0 else "Front")+"_carrier_seat_rib_inside_catch_base",-119.3,119.3,y0,y1,53.18,59.09,clay,r=3.9,ed=0.)
        n="Left" if a<0 else "Right"
        x=a*132.2
        coat_rect(c,n+"_molded_side_carry_grip",x-4.32,x+4.32,-32.3,32.3,40.46,47.39,smoke,r=3.41,ed=0.)
        for b in (-1,1):
            X=a*108.33;Y=b*78.19
            coat_rect(c,n+("_Rear" if b<0 else "_Front")+"_rubber_workbench_foot",X-12.,X+12.,Y-7.38,Y+7.38,0.,2.89,pad,r=4.6,ed=0.)

def propagation(c,ms):
    clay,carrier,cups,smoke,clear,metal,pad=ms
    mesh(c,CARRIER,carrier_mesh(),carrier)
    for i,(x,y) in enumerate(CUPS,1):
        o=mesh(c,CELL+f"{i:02d}",cup_mesh(x,y),cups)
        o["true_bottom_drains"]=4

def dome(c,ms):
    clay,carrier,cups,smoke,clear,metal,pad=ms
    r=((133.6,103.1,16.5,58.76),(135.2,104.04,17.15,59.19),(136.19,105.08,17.8,60.6),
       (136.45,105.44,18.2,62.45),(135.88,104.81,18.11,64.95),(134.35,103.52,18.28,68.65),
       (133.4,102.66,18.33,73.4),(129.7,98.7,18.55,104.32),(126.2,94.8,18.8,123.48),
       (123.3,91.9,18.45,130.28),(120.16,88.45,18.25,133.47),(115.92,84.79,17.85,135.37),
       (109.9,80.12,17.19,136.18),(75.42,62.52,20.99,136.35),(36.23,33.50,16.21,136.35),
       (25.34,25.34,25.34,136.12),(24.91,24.91,24.91,135.58),(24.91,24.91,24.91,134.6),
       (25.54,25.54,25.54,134.39),(36.16,33.44,16.32,134.57),(74.82,61.97,20.59,134.61),
       (109.72,80.08,17.38,134.43),(114.98,84.06,17.17,133.73),(119.14,87.40,17.76,131.88),
       (121.89,90.59,17.78,128.69),(124.68,93.27,18.21,122.67),(128.12,97.12,18.13,103.67),
       (131.85,101.05,17.91,72.86),(132.79,101.99,17.8,68.33),(134.23,103.16,17.6,64.55),
       (134.71,103.62,17.29,62.3),(134.50,103.35,17.10,61.32),(133.6,103.1,16.52,60.40))
    N=128;v=[];f=[]
    for w,h,R,z in r:
        for i in range(N):
            t=math.tau*i/N
            x,y=onhole(math.cos(t),math.sin(t),(0.,0.,w,h,R))
            v.append((x,y,z))
    for j in range(len(r)):
        a=j*N;b=((j+1)%len(r))*N
        for k in range(N):
            q=(k+1)%N;f.append((a+k,a+q,b+q,b+k))
    uv=[[(.5+v[k][0]/276.,.5+v[k][1]/218.+v[k][2]/242.) for k in p] for p in f]
    o=mesh(c,DOME,(v,f,uv),clear)
    for p in o.data.polygons:p.use_smooth=True

def rotatexy(x,y,a):return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)

def vent_mesh(outer,central,lo,hi):
    Q=4;sub=10;n=Q*sub
    angles=[-math.pi/4+j*math.tau/n for j in range(n)]
    out=[rotatexy(outer,0.,t) for t in angles];inside=[rotatexy(central,0.,t) for t in angles]
    mid=[rotatexy((outer+central)*.5,0.,angles[sub*i]) for i in range(Q)]
    p=out+inside+mid;pair=[]
    for i in range(Q):
        a=i*sub;b=(i+1)*sub;phi=i*math.tau/Q
        cx,cy=rotatexy(VENTR,0.,phi)
        border=[j%n for j in range(a,b+1)]+[2*n+(i+1)%Q]+[n+j%n for j in range(b,a-1,-1)]+[2*n+i]
        inner=[]
        for j in border:
            x,y=p[j];a=math.atan2(y-cy,x-cx)-phi
            x,y=rotatexy(4.08*math.cos(a),5.17*math.sin(a),phi)
            inner.append(len(p));p.append((cx+x,cy+y))
        pair.append((border,inner))
    k=len(p);v=[(x,y,z) for z in (lo,hi) for x,y in p];f=[]
    for b,h in pair:
        for i in range(len(b)):
            j=(i+1)%len(b)
            for a in (0,k):f.append((a+b[i],a+b[j],a+h[j],a+h[i]))
            f.append((h[i],h[j],h[j]+k,h[i]+k))
    for b in (0,n):
        for i in range(n):
            q=(i+1)%n
            f.append((b+i,b+q,b+q+k,b+i+k))
    uv=[[(.5+v[j][0]/56.,.5+v[j][1]/56.) for j in p] for p in f]
    return v,f,uv

def vent(c,m):
    clay,carrier,cups,smoke,clear,metal,pad=m
    mesh(c,FIXER,vent_mesh(26.1,3.38,134.2,136.58),smoke)
    mesh(c,ROTOR,vent_mesh(24.73,3.35,136.83,139.11),metal)
    mesh(c,"Independent_adjustment_pin_and_knob",
         blank(circle(0.,0.,3.14,56),flat(134.44),flat(144.61)),smoke)
    mesh(c,"Raised_rotor_open_reference_index",blank(rounded(-1.07,1.07,19.3,22.88,.82),flat(138.97),flat(139.89)),carrier)
    mesh(c,"Small_fixed_dome_index_point",blank(circle(0.,27.0,1.22,36),flat(135.34),flat(137.03)),metal)

def materials():
    clear,b=mat("H050 smoke-clear thin dome",.137,(.929,.963,.955))
    b.inputs["Transmission Weight"].default_value=1.;b.inputs["IOR"].default_value=1.445
    return (mat("H050 roasted sienna • root tray exterior",.651,(.297,.155,.102),.11)[0],
            mat("H050 warm muted olive • open carrier",.609,(.184,.227,.139),.09)[0],
            mat("H050 warm kiln moss • independent starter cups",.696,(.231,.279,.179),.035)[0],
            mat("H050 burnt charcoal sage • vent and grip",.695,(.093,.117,.086),.19)[0],clear,
            mat("H050 muted brass • rotating top and index",.468,(.332,.224,.141),.58)[0],
            mat("H050 muted charcoal • underside worktop feet",.794,(.060,.052,.041))[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H050 Small Dawn • independent 12-cell seed starter and rotary humidity cover",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original visual starter, separate clear cover, bottom tray and actual drains. No performance guarantee."
    m=materials()
    base(collection("01 • Open bottom tray and grip shells",c),m)
    propagation(collection("02 • Open canopy carrier and twelve independent drain cells",c),m)
    q=collection("03 • Lift-off transparent cover and rotary ventilation",c)
    dome(q,m);vent(q,m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=160.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None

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
            eu=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if bad or vol<=0. or not o.data.uv_layers or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            if n.startswith(CELL) and eu!=-6:raise ValueError("four drains per molded cell required")
            if n==CARRIER and eu!=-22:raise ValueError("twelve carrier passages required")
            if n in (FIXER,ROTOR) and eu!=-8:raise ValueError("four vent passages plus central axle required")
            data.append((n,raw,bad,round(vol,14),eu))
        finally:bm.free()
    d=(0.,0.,-1.)
    for i,(x,y) in enumerate(CUPS,1):
        o=obs[CELL+f"{i:02d}"]
        if cast(obs[CARRIER],(x,y,72.),d,35.) is not None:raise ValueError("carrier blocks independent cell insertion")
        p=cast(o,(x,y,72.),d,75.)
        if p is None:raise ValueError("cell separated base web missing")
        close(p[2],UF,.05,"actual inner cup floor")
        for a in (-.47,.47):
            for b in (-.47,.47):
                if cast(o,(x+HI*a,y+HI*b,71.),d,70.) is not None:
                    raise ValueError("real downward cell drain obstructed")
    for s,n in ((-1.,"Rear"),(1.,"Front")):
        p=cast(obs[n+"_carrier_seat_rib_inside_catch_base"],(0.,s*88.7,68.),d,24.)
        if p is None:raise ValueError("carrier has no load ledge")
        close(p[2],59.09,.06,"carrier meets independent base seats")
    p=cast(obs[BASE],(0.,0.,70.),d,75.)
    if p is None:raise ValueError("open bottom water tray missing")
    close(p[2],5.22,.06,"actual collecting tray floor")
    if cast(obs[DOME],(0.,0.,149.),d,110.) is not None:
        raise ValueError("real dome vent mounting aperture obstructed")
    if cast(obs[DOME],(53.,32.,147.),d,115.) is None:raise ValueError("actual transparent cover crown missing")
    for i in range(4):
        a=math.tau*i/4.;x,y=rotatexy(VENTR,0.,a)
        if any(cast(obs[n],(x,y,149.),d,23.) is not None for n in (FIXER,ROTOR)):
            raise ValueError("aligned vent not open")
        x,y=rotatexy(x,y,-math.pi/4.)
        if cast(obs[ROTOR],(x,y,149.),d,23.) is None:raise ValueError("closed vent sector missing geometric block")
    return {"format":label,"passed":True,"parts":data,"removable_cells":12,"through_drain_holes":48,
            "functional_vent_states":[0,45],"lift_off_dome":True,"bottom_air_spacer_mm":LOWF-5.22}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        tran=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q.get("materials",[])]
        if len(q.get("meshes",[]))!=EXPECTED or sum(x>.9 for x in tran)!=1:
            raise ValueError("GLB independent geometry and clear dome extension needed")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UVs missing")
        d["glb_clear_dome_transmission"]=True
    print("H050 QA "+json.dumps(d),flush=True)

def sprouts(c):
    soil,_=mat("Photo only • raw dark brown growing medium",.927,(.081,.052,.035))
    green,_=mat("Photo only • unvarnished modest green seedling pair",.532,(.181,.324,.105))
    pale,_=mat("Photo only • yellow-green youngest seedling",.507,(.264,.378,.132))
    vein,_=mat("Photo only • pale green seedling midrib",.605,(.254,.331,.108))
    for i,(x,y) in enumerate(CUPS,1):
        v,f,u=blank(rounded(x-21.2,x+21.2,y-21.2,y+21.2,5.03),flat(37.1),flat(54.38))
        mesh(c,f"Photo only dark substrate cell {i:02d}",(v,f,u),soil)
        if i in (4,9):continue
        z=72.8+(i%4)*5.6;sg=-1 if i%2 else 1
        p=[(x-.35,y+.15,53.8),(x+1.12,y-.26,z-10.2),(x+sg*2.11,y-1.3,z)]
        pipe(c,f"Photo only sprouting stem {i:02d}",p,.72,green,True,reference=(.29,.85,.23))
        for j,n in enumerate((-1.,1.)):
            q=(x+n*(17.3+(i%3)*1.65),y+(2.3 if j else -2.1),z+8.1-(i%4))
            leaf(c,f"Photo only seedling cotyledon {i:02d}_{j}",p[-1],q,5.13+(i%3)*.66,
                 pale if j==1 else green,vein)
        if i in (3,6,8,11):
            leaf(c,f"Photo only seedling center true leaf {i:02d}",p[-1],(x+sg*3.3,y+2.1,z+19.3),4.26,green,vein)

def stage(sc,view):
    g=collection("Photo only • quiet gray-green windowsill",sc.collection)
    ground,_=mat("Photo only • warm muted stone indoor sill",.853,(.179,.168,.145))
    wall,_=mat("Photo only • desaturated sage-blue windowsill wall",.877,(.113,.144,.148))
    coat_rect(g,"Photo grey window ledge and workspace",-650.,650.,-380.,605.,-29.,-.4,ground,r=11.9,ed=0.)
    coat_rect(g,"Photo sage wall",-647.,647.,-298.,-274.,-2.,598.,wall,r=10.7,ed=0.)
    if view in ("hero","planted"):sprouts(g)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view in ("stack","planted") and a.format!="blend":raise ValueError("detached demonstration requires native collection layout")
    load(a);sc=bpy.context.scene
    if a.view=="stack":
        for o in bpy.data.collections["02 • Open canopy carrier and twelve independent drain cells"].all_objects:
            o.location.z+=.059
        for o in bpy.data.collections["03 • Lift-off transparent cover and rotary ventilation"].all_objects:
            o.location.z+=.127
    elif a.view=="planted":
        for o in bpy.data.collections["03 • Lift-off transparent cover and rotary ventilation"].all_objects:
            o.location.x+=.334;o.location.y-=.131;o.location.z-=.05784
    elif a.view=="drain":
        o=sc.objects[CELL+"11"]
        m=Matrix.Translation(Vector((.114,.024,.063)))@Matrix.Rotation(math.radians(31.),4,"X")@Matrix.Translation(Vector((-.030,-.060,0.)))
        o.matrix_world=m@o.matrix_world
        for n in (DOME,FIXER,ROTOR,"Independent_adjustment_pin_and_knob","Raised_rotor_open_reference_index","Small_fixed_dome_index_point"):
            bpy.data.objects.remove(sc.objects[n],do_unlink=True)
    elif a.view=="vent":
        m=Matrix.Rotation(math.pi/4.,4,"Z")
        for n in (ROTOR,"Raised_rotor_open_reference_index"):
            o=sc.objects[n];o.matrix_world=m@o.matrix_world
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=14;sc.cycles.transmission_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.79);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.22
    sc.world=bpy.data.worlds.new("Photo only • softly filtered spring light");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.529,.571,.607,1.)
    bg.inputs["Strength"].default_value=.39
    for label,p,watts,w,h,col,look in (
        ("Raking clear dome key",(-.231,.257,.348),13.0,.158,.283,(1.,.907,.77),(0.,.0,.075)),
        ("Neutral seedling fill",(.234,.234,.279),8.36,.179,.224,(.895,.945,1.),(.023,.037,.068)),
        ("Detail vent natural light",(.026,-.141,.296),7.56,.207,.16,(1.,.931,.818),(.018,.005,.121)),
        ("Thin clay wall warm lift",(-.124,.093,.075),1.63,.089,.145,(1.,.923,.837),(-.055,.021,.04))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object;l.name="Photo only • "+label
        l.data.energy=watts;l.data.shape="RECTANGLE";l.data.size=w;l.data.size_y=h;l.data.color=col;aim(l,look)
    if a.view=="hero":pos,look,zoom=(.216,.42,.304),(.002,0.,.072),.393
    elif a.view=="planted":pos,look,zoom=(.252,.518,.486),(.121,-.032,.068),.578
    elif a.view=="stack":pos,look,zoom=(.133,.454,.355),(0.,.006,.131),.418
    elif a.view=="drain":pos,look,zoom=(.220,.266,.076),(.117,.022,.075),.167
    else:pos,look,zoom=(.072,.155,.309),(.006,0.,.132),.128
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0008;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
