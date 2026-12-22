"""H040 • Cinder Cradle, original free-standing curved firewood rack.
Typology references for log containment and open steel:
https://www.rejuvenation.com/products/colby-log-holder/
https://www.blomus.com/en/article/68051/firewood-rack-aska-colour-stainless-steel
Split-log witness is only used in installed/loaded render memory. Concept geometry,
not a load, stability, proximity-to-heat or installation claim.
"""
import argparse,json,math,random,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle

ID="H040"
REFS=("https://www.rejuvenation.com/products/colby-log-holder/",
      "https://www.blomus.com/en/article/68051/firewood-rack-aska-colour-stainless-steel")
HALF=220.
LOW=65.
LIFT=214.
CURVE=1.62
THICK=4.7
ROWS=(-116.5,-38.2,38.2,116.5)
CROSS=math.cosh(CURVE)-1.
EXPECTED=26

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","loaded","detail","foot","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep output in local Studio")
    return a

def pz(x):return LOW+LIFT*(math.cosh(CURVE*x/HALF)-1.)/CROSS
def slope(x):return LIFT*CURVE/HALF*math.sinh(CURVE*x/HALF)/CROSS

def surface_at(x):
    # Solve independent analytic section for top-face height at fixed world X.
    a=max(-HALF,x-4.);b=min(HALF,x+4.)
    for k in range(32):
        c=(a+b)/2.;s=slope(c)
        if c-.5*THICK*s/math.sqrt(1.+s*s)>x:b=c
        else:a=c
    t=(a+b)/2.;s=slope(t)
    return pz(t)+THICK*.5/math.sqrt(1.+s*s)

def dash(c,n,mesh,m,pose=lambda x,y,z:(x,y,z)):
    v,f,u=mesh
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def bore(c,n,outer,inner,a,b,m,pose):
    k=len(outer);v=[(x,z,y) for pr,y in ((outer,a),(outer,b),(inner,b),(inner,a)) for x,z in pr]
    f=[]
    for j in range(4):
        start=j*k;end=((j+1)%4)*k
        for i in range(k):
            q=(i+1)%k;f.append((start+i,start+q,end+q,end+i))
    u=[[(.5+v[i][0]/463.,v[i][1]/297.) for i in p] for p in f]
    return dash(c,n,(v,f,u),m,pose)

def seat(c,n,cy,m):
    # Raked section lip is in the neutral sweep, not a subpixel bevel modifier.
    v=[];f=[];u=[];N=125;edge=.62
    for j in range(N):
        x=HALF*(2.*j/(N-1)-1.);z=pz(x);s=slope(x)
        nx=-s/math.sqrt(1.+s*s);nz=1./math.sqrt(1.+s*s)
        w=14.18+1.16*(1.-(x/HALF)**2)
        a=THICK*.5
        for y,t in ((-w+edge,-a),(w-edge,-a),(w,-a+edge),(w,a-edge),
                    (w-edge,a),(-w+edge,a),(-w,a-edge),(-w,-a+edge)):
            v.append((x+nx*t,cy+y,z+nz*t))
    for j in range(N-1):
        for i in range(8):
            q=(i+1)%8;a=j*8
            f.append((a+i,a+q,a+q+8,a+i+8))
    f.extend((tuple(range(7,-1,-1)),tuple(range((N-1)*8,N*8))))
    u=[[(.5+v[i][0]/455.,.5+(v[i][1]-cy)/33.) for i in q] for q in f]
    ob=dash(c,n,(v,f,u),m)
    for p in ob.data.polygons:p.use_smooth=p.index<len(f)-2
    return ob

def pie_xz(c,n,p,a,b,m):
    return dash(c,n,blank(p,flat(a),flat(b)),m,lambda x,z,y:(x,y,z))

def tie_rail(c,n,x,z,a,b,m):
    p=rounded(x-7.8,x+7.8,z-9.8,z+9.8,4.6)
    q=rounded(x-6.45,x+6.45,z-8.52,z+8.52,3.65)
    return bore(c,n,p,q,a,b,m,lambda x,z,y:(x,y,z))

def kicked_bridge(c,n,side,m):
    q=[(-180.2,4.51),(-185.8,9.86),(-180.1,17.82),(-150.4,29.8),(-123.5,48.6),(-106.,68.1),
       (-98.4,77.86),(-91.3,83.8),(-80.4,82.45),(-66.7,68.8),(-39.7,56.6),(0.,50.5),
       (39.7,56.6),(66.7,68.8),(80.4,82.45),(91.3,83.8),(98.4,77.86),(106.,68.1),(123.5,48.6),
       (150.4,29.8),(180.1,17.82),(185.8,9.86),(180.2,4.51),(157.2,4.51),(148.8,10.8),(126.0,26.69),
       (99.6,42.8),(82.9,47.82),(57.9,40.75),(0.,32.45),(-57.9,40.75),(-82.9,47.82),(-99.6,42.8),
       (-126.0,26.69),(-148.8,10.8),(-157.2,4.51)]
    # This silhouette is clockwise. Inset the two broad sides by a real .68 mm chamfer.
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(q,q[1:]+q[:1]))<0.:q=q[::-1]
    norms=[]
    for a,b in zip(q,q[1:]+q[:1]):
        dx=b[0]-a[0];dz=b[1]-a[1];d=math.hypot(dx,dz)
        norms.append((-dz/d,dx/d))
    inner=[]
    for i,(x,z) in enumerate(q):
        a,b=norms[i-1],norms[i];den=1.+a[0]*b[0]+a[1]*b[1]
        inner.append((x+.68*(a[0]+b[0])/den,z+.68*(a[1]+b[1])/den))
    K=len(q);base=side*116.5
    rows=((-12.2,inner),(-11.52,q),(11.52,q),(12.2,inner))
    v=[(x,base+y,z) for y,p in rows for x,z in p]
    f=[tuple(range(K-1,-1,-1)),tuple(range(3*K,4*K))]
    for j in range(3):
        for i in range(K):
            k=(i+1)%K;a=j*K
            f.append((a+i,a+k,a+k+K,a+i+K))
    u=[[(.5+v[i][0]/389.,v[i][2]/92.) for i in p] for p in f]
    return dash(c,n,(v,f,u),m)

def rails(c,m):
    iron,bronze,seam,pad=m
    for j,y in enumerate(ROWS,1):seat(c,"Open_rolled_stock_cradle_bow_"+str(j),y,iron)
    for s,tag in ((-1.,"L"),(1.,"R")):
        x=s*89.
        tie_rail(c,tag+"_hollow_under_rack_tie",x,84.3,-140.5,140.5,seam)
        p=rounded(x-7.35,x+7.35,75.3,93.3,4.3)
        for a,n in ((-1.,"B"),(1.,"F")):
            lo,hi=sorted((a*139.5,a*142.65))
            pie_xz(c,tag+"_"+n+"_pressed_tie_end_plug",p,lo,hi,iron)
        xx=s*219.2;zz=278.1
        q=annulus(xx,zz,6.55,4.92,-142.1,142.1,64)
        r=dash(c,tag+"_long_hollow_oxide_bronze_top_rail",q,bronze,lambda x,z,y:(x,y,z))
        for p in r.data.polygons:p.use_smooth=True
        for s2,n in ((-1.,"B"),(1.,"F")):
            lo,hi=sorted((s2*141.7,s2*144.23))
            q=blank(circle(xx,zz,6.16,56),flat(lo),flat(hi))
            dash(c,tag+"_"+n+"_top_rail_flush_end_plug",q,bronze,lambda x,z,y:(x,y,z))

def feet(c,m):
    iron,bronze,seam,pad=m
    for side,tag in ((-1.,"B"),(1.,"F")):
        kicked_bridge(c,tag+"_raised_flared_cast_ground_bridge",side,iron)
        y=side*116.5
        for s,name in ((-1.,"L"),(1.,"R")):
            x=s*169.3
            coat_rect(c,tag+"_"+name+"_removable_nominal_floor_pad",x-13.65,x+13.65,y-10.6,y+10.6,0.,5.41,pad,r=4.75,ed=0.)
            p=circle(s*89.,y,4.12,40)
            dash(c,tag+"_"+name+"_visible_saddle_fastener",blank(p,flat(91.6),flat(96.7)),bronze)

def materials():
    return (mat("H040 Burnt umber • satin rolled steel",.488,(.124,.088,.068),.55)[0],
            mat("H040 Warm tobacco • thin burnished bronze",.422,(.322,.214,.141),.62)[0],
            mat("H040 Dark chestnut • pressed hollow rails",.537,(.077,.057,.047),.39)[0],
            mat("H040 Cordovan graphite • floor isolators",.775,(.041,.041,.043))[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H040 Cinder Cradle • open curved fireside log rack",sc.collection)
    c["references"]=list(REFS);c["scope"]="Concept geometry, not a tested product or a carrying sling."
    m=materials();rails(collection("01 • real open slats and independent upper rails",c),m)
    feet(collection("02 • cast bridges, fasteners and nominal ground contact",c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,limit=300.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(a/1000. for a in p)),inv.to_3x3()@Vector(d),distance=limit/1000.)
    return tuple(1000.*v for v in o.matrix_world@q) if ok else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    out=[];straps=[]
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
            out.append((n,raw,bad,round(vol,13)))
        finally:bm.free()
    for j,y in enumerate(ROWS,1):
        ob=obs["Open_rolled_stock_cradle_bow_"+str(j)];straps.append(ob)
        for x in (-171.,-89.,0.,89.,171.):
            p=cast(ob,(x,y,302.),(0,0,-1))
            if p is None:raise ValueError("bow missing load surface")
            close(p[2],surface_at(x),.16,"real curved strap surface")
    for y in (-78.3,0.,78.3):
        if any(cast(o,(0.,y,301.),(0,0,-1)) is not None for o in straps):
            raise ValueError("blocked open air space between bowed straps")
    for tag,x in (("L",-89.),("R",89.)):
        ob=obs[tag+"_hollow_under_rack_tie"]
        if cast(ob,(x,-151.,84.3),(0,1,0),299.) is not None or cast(ob,(x+7.2,-151.,84.3),(0,1,0),299.) is None:
            raise ValueError("longitudinal box rail is not a true hollow section")
    for n,o in obs.items():
        if n.endswith("_nominal_floor_pad"):
            z=1000.*min((o.matrix_world@v.co).z for v in o.data.vertices)
            close(z,0.,.035,"nominal floor contact")
    return {"format":label,"passed":True,"parts":out,"open_spans_mm":[round(ROWS[i+1]-ROWS[i]-30.68,2) for i in range(3)],
            "center_loaded_surface_mm":round(surface_at(0.),3),"reference_load":"Only a disposable split-log witness is rendered."}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=4 or any(
            "TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB separate UV, material and geometry count required")
        d["glb_materials"]=len(q["materials"])
    print("H040 QA "+json.dumps(d),flush=True)

def log_shape(seed,at,cy,length,a,b,roll):
    rng=random.Random(seed)
    path=[]
    # Split chord with chipped corners and a deeply faceted bark underside.
    raw=[(-.96,.27),(-.84,.49),(-.49,.53),(-.31,.39),(.16,.43),(.41,.48),(.75,.39),
         (.91,.18),(1.0,-.15),(.86,-.41),(.65,-.68),(.42,-.91),(.12,-1.),
         (-.21,-.90),(-.54,-.77),(-.80,-.55),(-.98,-.26),(-1.02,-.01)]
    edge=[(x*(1.+rng.uniform(-.10,.10)),z+rng.uniform(-.068,.068)) for x,z in raw]
    for i,t in enumerate((0.,.07,.23,.42,.63,.84,.93,1.)):
        u=(1.+rng.uniform(-.065,.068));dx=rng.uniform(-2.2,2.2);dz=rng.uniform(-2.5,2.5)
        dy=rng.uniform(-.82,.82) if i not in (0,7) else 0.
        shape=[]
        for k,(x,z) in enumerate(edge):
            xx=a*x*u+dx;zz=b*z*u+dz;az=roll+(.028*math.sin(t*math.pi+.5))
            rx=xx*math.cos(az)-zz*math.sin(az);rz=xx*math.sin(az)+zz*math.cos(az)
            shape.append((at+rx,rz))
        path.append((cy+length*(t-.5)+dy,shape))
    return path

def span_z(section,x):
    q=[]
    for (a,z),(b,w) in zip(section,section[1:]+section[:1]):
        if min(a,b)<=x<=max(a,b) and abs(a-b)>1.e-10:q.append(z+(w-z)*(x-a)/(b-a))
    if len(q)>1:return min(q),max(q)
    return None

def section_at(path,y):
    if path[0][0]-1.e-8<=y<path[0][0]:y=path[0][0]
    if path[-1][0]<y<=path[-1][0]+1.e-8:y=path[-1][0]
    for (p,a),(q,b) in zip(path,path[1:]):
        if p<=y<=q:
            w=(y-p)/(q-p)
            return [(x+(x2-x)*w,z+(z2-z)*w) for (x,z),(x2,z2) in zip(a,b)]
    return None

def stack_height(path,stack):
    # Solve support offsets from the swept sections: real cradle contact plus earlier log witness top surfaces.
    h=-1000.;rvs=-1000.
    for cy in ROWS:
        sec=section_at(path,cy)
        if sec:
            a=min(x for x,z in sec);b=max(x for x,z in sec)
            for i in range(120):
                x=a+.002+(b-a-.004)*i/119.
                q=span_z(sec,x)
                if q:
                    rvs=max(rvs,surface_at(x)-q[0])
    h=rvs
    witness=[]
    for past,offset in stack:
        a=max(path[0][0],past[0][0]);b=min(path[-1][0],past[-1][0]);peer=-1.e9
        if a<b:
            for i in range(23):
                y=a+(b-a)*i/22.
                c=section_at(path,y);d=section_at(past,y)
                x0=max(min(x for x,z in c),min(x for x,z in d))+1.e-4
                x1=min(max(x for x,z in c),max(x for x,z in d))-1.e-4
                if x0<x1:
                    for j in range(85):
                        x=x0+(x1-x0)*j/84.
                        u,v=span_z(c,x),span_z(d,x)
                        if u and v:peer=max(peer,v[1]+offset-u[0])
        witness.append(peer)
        h=max(h,peer)
    return h,rvs,witness

def witness_stack():
    a=[]
    for vals in ((401,-122.,-9.,275.,49.,36.,.19),(402,-12.,9.,295.,48.,43.,-.19),
                 (403,108.,-8.,268.,53.,45.,.12),(404,-70.,-1.,289.,53.,41.,-.13),
                 (405,60.,6.,291.,54.,38.,.13)):
        p=log_shape(*vals)
        h,strap,others=stack_height(p,a)
        a.append((p,h-.45))
        if not 40.<h<300.:raise ValueError("stage-only split logs lost proper support")
    return a

def log_materials():
    bark,bs=mat("Photo only • dark charless ridged split oak bark",.892,(.190,.102,.059))
    cut,cs=mat("Photo only • golden split oak end rings",.844,(.381,.214,.115))
    split,ss=mat("Photo only • lighter dry oak fiber",.879,(.322,.191,.106))
    for mm,shader,kind in ((bark,bs,"bark"),(cut,cs,"end"),(split,ss,"split")):
        n=mm.node_tree.nodes;l=mm.node_tree.links
        q=n.new("ShaderNodeTexCoord")
        f=n.new("ShaderNodeTexNoise")
        f.inputs["Scale"].default_value=3.8 if kind=="end" else 5.7
        f.inputs["Detail"].default_value=3.9
        if kind=="end":
            w=n.new("ShaderNodeTexWave");w.wave_type="RINGS";w.rings_direction="Z";w.inputs["Scale"].default_value=12.7
            w.inputs["Distortion"].default_value=4.31;w.inputs["Detail"].default_value=2.82
            qx=n.new("ShaderNodeVectorMath");qx.operation="SUBTRACT";qx.inputs[1].default_value=(.478,.444,0.)
            l.new(q.outputs["UV"],qx.inputs[0]);l.new(qx.outputs["Vector"],w.inputs["Vector"]);source=w.outputs["Color"]
        else:
            qx=n.new("ShaderNodeVectorMath");qx.operation="MULTIPLY"
            qx.inputs[1].default_value=(22.,.75,19.) if kind=="bark" else (9.2,1.1,11.4)
            l.new(q.outputs["Generated"],qx.inputs[0]);l.new(qx.outputs["Vector"],f.inputs["Vector"]);source=f.outputs["Fac"]
        r=n.new("ShaderNodeValToRGB")
        dark,light={"bark":((.078,.039,.022),(.244,.143,.087)),
                    "end":((.226,.116,.053),(.569,.357,.182)),
                    "split":((.191,.094,.043),(.473,.282,.143))}[kind]
        r.color_ramp.elements[0].position=.12
        r.color_ramp.elements[0].color=(*dark,1.)
        r.color_ramp.elements[1].position=.9
        r.color_ramp.elements[1].color=(*light,1.)
        l.new(source,r.inputs[0]);l.new(r.outputs["Color"],shader.inputs["Base Color"])
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.29
        b.inputs["Distance"].default_value=.0014 if kind=="bark" else .00043
        l.new(source,b.inputs["Height"]);l.new(b.outputs["Normal"],shader.inputs["Normal"])
    return bark,cut,split

def witness(c):
    ms=log_materials()
    for i,(path,off) in enumerate(witness_stack()):
        k=len(path[0][1]);faces=[];us=[];ids=[]
        v=[(x,y,z+off) for y,q in path for x,z in q]
        for j in range(len(path)-1):
            for q in range(k):
                r=(q+1)%k;a=j*k
                faces.append((a+q,a+r,a+r+k,a+q+k));ids.append(2 if q<6 else 0)
                us.append(((q/k,j/7.),(r/k,j/7.),(r/k,(j+1)/7.),(q/k,(j+1)/7.)))
        for j in (0,len(path)-1):
            rr=tuple(range(j*k,j*k+k))
            faces.append(rr if j else rr[::-1]);ids.append(1)
            x0=sum(v[t][0] for t in rr)/k+.9;z0=off-8.0
            us.append([(.5+(v[t][0]-x0)/137.,.5+(v[t][2]-z0)/131.) for t in faces[-1]])
        o=dash(c,f"Photo only split oak load witness {i+1:02d}",(v,faces,us),ms[0])
        for m in ms[1:]:o.data.materials.append(m)
        for p,mid in zip(o.data.polygons,ids):p.material_index=mid

def stage(sc,view):
    c=collection("Photo only • slate and limestone fireside backdrop",sc.collection)
    slate,_=mat("Photo only • matte blue-slate plaster",.864,(.098,.129,.134))
    floor,_=mat("Photo only • lightly honed cool gray slab",.831,(.178,.185,.175))
    coat_rect(c,"Photo slate wall",-1030.,1030.,-410.,-371.,-42.,1003.,slate,r=9.2,ed=0.)
    coat_rect(c,"Photo cool stone ground",-1480.,1480.,-592.,1510.,-67.,-.45,floor,r=9.1,ed=0.)
    if view in ("loaded","installed"):witness(c)
    if view=="installed":
        hearth,_=mat("Photo only • smoked beige plaster hearth margin",.852,(.216,.170,.127))
        dark,_=mat("Photo only • unlit fireplace recess",.861,(.065,.061,.057))
        coat_rect(c,"Photo partial fireplace side jamb",297.,471.,-415.,-218.5,-5.,660.,hearth,r=8.0,ed=0.)
        coat_rect(c,"Photo partial dark fireplace opening",466.3,888.,-381.,-366.,-4.4,534.,dark,r=9.4,ed=0.)
        coat_rect(c,"Photo partial limestone apron",350.,906.,-376.,-74.,-.43,25.29,hearth,r=8.2,ed=0.)
        coat_rect(c,"Photo base trim behind rack",-1000.,267.,-374.,-355.,-.38,48.,hearth,r=5.2,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view)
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
    sc.view_settings.exposure=-1.18
    sc.world=bpy.data.worlds.new("Photo only • restrained warm interior");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.501,.536,.565,1.);b.inputs["Strength"].default_value=.36
    for label,p,w,h,e,color in (
        ("Long warm side key",(-.448,.521,.638),.49,.38,32.,(1.,.873,.754)),
        ("Cooler fill for underside",(.394,.417,.275),.33,.32,14.,(.835,.906,1.)),
        ("Edge glint over slats",(.127,-.152,.689),.35,.17,16.,(1.,.934,.871))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object
        l.name="Photo only • "+label;l.data.energy=e;l.data.shape="RECTANGLE";l.data.size=w;l.data.size_y=h
        l.data.color=color;aim(l,(0.,.015,.13))
    if a.view=="hero":pos,look,zoom=(.483,.744,.479),(0.,.012,.141),.599
    elif a.view=="loaded":pos,look,zoom=(-.363,.836,.441),(.001,.011,.151),.615
    elif a.view=="installed":pos,look,zoom=(.401,1.01,.51),(.103,-.032,.195),.862
    elif a.view=="detail":pos,look,zoom=(.449,.524,.361),(.158,.069,.190),.337
    else:pos,look,zoom=(.356,.561,.226),(.09,.115,.055),.327
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO"
    cam.data.ortho_scale=zoom;cam.data.clip_start=.001;aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
