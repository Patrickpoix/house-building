"""H052 • Fen Drop: independent closed-reservoir porous-clay planter waterer.
Function only; original tri-lobed form and refill plug:
https://www.scheurich.de/en/presse/copa-scheurich/
https://www.blumat.com/en/blumat-classic/function
The modeled connected cavities and bulk ceramic wall are dimensional witnesses.
This visual asset does not model permeability, watering rate or results.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat
from h003_mailbox import coat_rect
from h009_city_stroller import pipe
from h048_root_ledger_wall_propagation_rack import leaf

ID="H052"
REFS=("https://www.scheurich.de/en/presse/copa-scheurich/","https://www.blumat.com/en/blumat-classic/function")
CN="Closed_subsurface_porous_clay_cone_with_open_top"
GL="One_piece_trilobed_glass_reservoir_open_at_both_mouths"
W="Separate_water_charge_with_curved_meniscus"
AD="Continuous_hollow_dark_bronze_transition_fitting"
UP="Lid_real_internal_silicone_seal"
LC="Reservoir_neck_silicone_bushing"
LS="Clay_ceramic_adapter_seat_gasket"
CP="Removable_olive_refill_plug_with_insertion_shank"
MARK="Lid_small_inlaid_drop_symbol"
EXPECTED=9
CONE=((2.43,.0),(3.38,.42),(4.73,2.1),(6.74,8.),(9.02,18.),(11.29,34.),
      (14.27,56.5),(16.65,73.3),(18.13,85.),(18.95,94.3),(19.03,98.59),
      (18.72,100.2),(17.93,101.),(13.73,101.),(13.31,100.36),(13.31,96.),
      (13.21,86.),(12.04,75.1),(10.17,58.1),(7.42,36.4),(5.35,21.6),(3.53,13.4),(2.51,11.72))
# Each glass/liquid station has (nominal radius, height, tri-lobe shaping strength).
GLASS=((10.56,114.11,0.),(11.21,114.67,0.),(11.52,116.11,0.),(11.56,125.53,0.),
       (13.6,131.8,.08),(21.33,139.2,.33),(30.47,147.65,.75),(38.21,161.4,.98),
       (41.73,178.1,1.),(41.46,192.04,1.),(39.03,204.65,1.),(34.44,217.86,.92),
       (26.12,230.25,.74),(18.46,237.1,.25),(15.65,241.05,.03),(15.37,244.2,0.),
       (16.63,246.12,0.),(17.01,248.6,0.),(16.59,249.83,0.),(15.73,250.32,0.),
       (13.32,250.32,0.),(12.76,249.43,0.),(12.16,247.88,0.),(12.21,244.94,0.),
       (12.57,241.64,.035),(15.55,236.19,.25),(23.77,228.48,.74),(31.95,216.16,.92),
       (36.43,203.42,1.),(38.58,191.17,1.),(38.89,178.79,1.),(35.42,162.43,.98),
       (28.24,149.52,.75),(19.18,141.21,.33),(11.51,133.27,.08),(8.21,126.17,0.),
       (7.97,116.05,0.),(7.83,114.11,0.))
CHARGE=((2.31,12.05,0.),(3.20,13.75,0.),(4.98,22.18,0.),(6.98,36.91,0.),
        (9.78,58.7,0.),(11.62,75.52,0.),(12.82,86.32,0.),(12.94,94.91,0.),
        (12.67,95.31,0.),(8.75,95.45,0.),(8.37,96.06,0.),(7.97,96.61,0.),(7.49,98.23,0.),
        (7.47,112.62,0.),(7.32,113.92,0.),(7.45,114.49,0.),(7.52,116.87,0.),
        (7.56,121.,0.),(7.69,126.26,0.),(10.98,133.55,.08),
        (18.59,141.66,.33),(27.55,149.88,.75),(34.74,162.77,.98),(38.17,178.92,1.),
        (37.88,191.09,1.),(36.22,201.2,1.),(35.86,202.81,1.),(35.32,203.01,1.),
        (34.12,202.61,.98),(32.33,202.49,.9),(28.92,202.46,.77),(24.8,202.46,.56))
ADAPTER=((11.97,95.86),(12.49,96.62),(12.62,99.68),(13.66,101.12),
         (18.33,101.12),(19.65,102.21),(20.22,103.64),(20.22,113.22),(19.7,116.02),
         (17.06,121.91),(15.73,124.32),(14.63,125.74),(12.08,125.74),(11.98,124.61),
         (11.89,115.19),(11.10,114.06),(8.02,114.06),(7.70,113.68),
         (7.69,98.18),(8.11,96.61),(8.76,95.86))
LC_PROFILE=((11.45,116.84),(11.85,116.65),(12.12,116.95),(12.16,118.78),(11.88,119.1),(11.47,118.93))
LS_PROFILE=((12.48,96.72),(12.88,96.51),(13.28,96.84),(13.41,99.02),(13.67,99.61),
            (13.69,100.28),(13.35,100.45),(12.59,100.24),(12.53,99.69))
LID=((8.13,241.32),(10.1,241.54),(10.91,242.24),(11.39,245.71),(11.48,249.06),(12.83,250.53),
     (17.61,250.53),(18.96,251.17),(19.35,252.31),(18.43,255.91),(16.75,257.44),
     (14.16,258.11),(9.02,258.48),(4.32,258.61))
TSEAL=((11.23,244.75),(11.67,244.67),(12.19,244.89),(12.40,245.7),(12.50,247.25),
       (12.31,247.97),(11.91,248.11),(11.45,247.81),(11.34,246.25))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","installed","refill","feed"),default="hero")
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


def radius(t,r,s,grip=0.):
    return r*(1.+s*(.076*math.cos(3.*t+.41)+.019*math.sin(6.*t-.32))+
              grip*(.58+.42*math.cos(18.*t+.18)))

def station(t,row,grip):
    r,z=row[:2];s=row[2] if len(row)==3 else 0.
    a=radius(t,r,s,grip)
    return a*math.cos(t),a*(1.-.155*s)*math.sin(t),z

def turn(c,n,rows,m,loop=False,seg=108,xy=(0.,0.),grips=None):
    if grips is None:grips={}
    v=[];f=[];uv=[]
    for j,row in enumerate(rows):
        for i in range(seg):
            x,y,z=station(i*math.tau/seg,row,grips.get(j,0.))
            v.append((x+xy[0],y+xy[1],z))
    chain=[0.]
    for a,b in zip(rows,rows[1:]+rows[:1] if loop else rows[1:]):
        chain.append(chain[-1]+math.hypot(a[0]-b[0],a[1]-b[1]))
    k=len(rows) if loop else len(rows)-1
    for j in range(k):
        a=j*seg;b=((j+1)%len(rows))*seg
        l=chain[j]/chain[-1];h=chain[j+1]/chain[-1]
        for i in range(seg):
            q=(i+1)%seg; u=i/seg; u1=(i+1)/seg
            f.append((a+i,a+q,b+q,b+i));uv.append(((u,l),(u1,l),(u1,h),(u,h)))
    if not loop:
        for ids in (tuple(range(seg-1,-1,-1)),tuple(range((len(rows)-1)*seg,len(rows)*seg))):
            f.append(ids);uv.append([(.5+(v[i][0]-xy[0])/253.,.5+(v[i][1]-xy[1])/253.) for i in ids])
    o=solid(n,v,f,uv,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def pbr_clay(n=1024):
    r=np.random.default_rng(5211902)
    broad=lattice(r,24,n);grain=lattice(r,195,n);micro=lattice(r,387,n)
    pores=np.maximum(0.,(.23-micro-.62*grain))*np.maximum(0.,.3-grain)*.96
    tone=1.+.062*broad+.066*grain-.284*pores
    base=np.array((.691,.433,.326),dtype=np.float32)*tone[...,None]
    rough=.775+.052*broad+.08*pores
    relief=.075*grain+.036*micro-.46*pores
    dx=.22*(np.roll(relief,-1,axis=1)-np.roll(relief,1,axis=1))
    dy=.22*(np.roll(relief,-1,axis=0)-np.roll(relief,1,axis=0))
    q=np.sqrt(1.+dx*dx+dy*dy)
    normal=np.stack((.5-.5*dx/q,.5+.5*dy/q,.5+.5/q),axis=-1)
    return base,np.broadcast_to(rough[...,None],normal.shape),normal

def materials(out):
    glass,g=mat("H052 soft linden green glass",.072,(.746,.872,.797))
    g.inputs["Transmission Weight"].default_value=1.;g.inputs["IOR"].default_value=1.455
    water,g=mat("H052 clear bulk water",.031,(.956,.988,.999))
    g.inputs["Transmission Weight"].default_value=1.;g.inputs["IOR"].default_value=1.333
    clay,b=mat("H052 soft red fired clay with real-grain PBR",.775,(.435,.162,.087))
    nt=clay.node_tree;maps={}
    with tempfile.TemporaryDirectory(prefix="_h052maps_",dir=out) as d:
        for name,pixels in zip(("BaseColor","Roughness","Normal"),pbr_clay()):
            p=Path(d)/("H052_clay_"+name+".png");png(p,pixels)
            im=bpy.data.images.load(str(p),check_existing=False)
            im.name="H052 fired clay "+name
            if name!="BaseColor":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im;maps[name]=t
    nt.links.new(maps["BaseColor"].outputs["Color"],b.inputs["Base Color"])
    sp=nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(maps["Roughness"].outputs["Color"],sp.inputs["Color"])
    nt.links.new(sp.outputs["Green"],b.inputs["Roughness"])
    nm=nt.nodes.new("ShaderNodeNormalMap");nm.uv_map="UVMap"
    nt.links.new(maps["Normal"].outputs["Color"],nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"],b.inputs["Normal"])
    dark=mat("H052 coffee bronze machined coupler",.37,(.198,.101,.062),.73)[0]
    rubber=mat("H052 low-sheen olive-black food-contact appearance silicone",.725,(.059,.066,.046))[0]
    cap=mat("H052 olive elastomer-sheathed refill stopper",.512,(.159,.195,.108),.035)[0]
    mark=mat("H052 tiny warm alloy cap drop inlay",.388,(.342,.231,.119),.61)[0]
    return clay,glass,water,dark,rubber,cap,mark

def products(c,m,a):
    clay,glass,water,machined,rubber,cap,mark=m
    k=collection("01 • Subsurface fired cone and true hollow feed",c)
    turn(k,CN,CONE,clay)
    turn(k,AD,ADAPTER,machined,True,grips={5:.016,6:.022,7:.022,8:.012})
    turn(k,LS,LS_PROFILE,rubber,True)
    turn(k,LC,LC_PROFILE,rubber,True)
    k=collection("02 • Hollow linden glass reservoir with independent water",c)
    turn(k,GL,GLASS,glass,True)
    turn(k,W,CHARGE,water)
    k=collection("03 • Refilling lid, insertion seal and tiny drop inlay",c)
    turn(k,CP,LID,cap,grips={7:.011,8:.018,9:.013})
    turn(k,UP,TSEAL,rubber,True)
    glyph=[(0.,5.3),(-1.22,3.52),(-2.81,1.02),(-3.28,-.88),(-2.76,-2.75),
           (-1.52,-3.77),(0.,-4.15),(1.52,-3.77),(2.76,-2.75),(3.28,-.88),(2.81,1.02),(1.22,3.52)]
    solid(MARK,*blank(glyph,flat(258.58),flat(258.81)),mark,k,(0.,0.))

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H052 Fen Drop • passive ceramic irrigation reservoir",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original indoor slow-watering asset; true connected cavities, porous-looking ceramic surface, no transport model or rate claim."
    products(c,materials(a.out),a)
    bpy.context.view_layer.update();verify("preflight")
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
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    rows=[];volumes={}
    hole=(GL,AD,LC,LS,UP)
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
            if e!=(0 if n in hole else 2):raise ValueError(f"{n}: expected cavity topology")
            volumes[n]=vol;rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for n,y,z_hi,z_lo in ((GL,.8,261.,112.),(AD,.8,130.,94.),(UP,.8,253.,240.)):
        if cast(obs[n],(.34,y,z_hi),(0.,0.,-1.),z_hi-z_lo) is not None:
            raise ValueError(n+": obstruction through the true bore")
    ceramic=cast(obs[CN],(.42,-.35,104.),(0.,0.,-1.),110.)
    if ceramic is None:raise ValueError("ceramic reservoir has no integral bottom")
    close(ceramic[2],11.72,.05,"real open-topped ceramic blind cavity")
    outside=cast(obs[CN],(.42,-.35,-3.),(0.,0.,1.),10.)
    if outside is None:raise ValueError("ceramic tip has no external base")
    close(outside[2],0.,.05,"blunt tip below real porous floor")
    for n,z,t in ((CN,52.,3.),(GL,187.4,2.),(AD,107.,10.)):
        a=cast(obs[n],(0.,.18,z),(1.,0.,0.),80.)
        b=cast(obs[n],(62.,.18,z),(-1.,0.,0.),80.)
        if a is None or b is None or b[0]-a[0]<t:raise ValueError(n+": no credible actual wall thickness")
    f=cast(obs[W],(1.17,.81,226.),(0.,0.,-1.),33.)
    if f is None:raise ValueError("independent water free surface")
    close(f[2],202.46,.06,"actual horizontal water interface")
    ml=volumes[W]*1.e6
    if not 130.<ml<370.:raise ValueError(f"unphysical visual charge {ml:.1f} ml")
    p=cast(obs[CP],(.35,.25,264.),(0.,0.,-1.),25.)
    if p is None or p[2]<258.:raise ValueError("true solid stopper closes the fill mouth")
    return {"format":label,"passed":True,"parts":rows,"separate_editable_assembly":True,
            "actual_hollow_glass_fitting_and_cone":True,"visual_water_charge_ml":round(ml,2),
            "permeability_and_flow_not_simulated":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        packed=[i.name for i in bpy.data.images if i.name.startswith("H052 fired clay ") and i.packed_file]
        if len(packed)!=3:raise ValueError("three packed real-grain images required")
        d["packed_clay_maps"]=sorted(packed)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in mats]
        clay=[m for m in mats if m.get("name","").startswith("H052 soft red fired clay")]
        if sum(x>.9 for x in trs)!=2 or len(q.get("meshes",[]))!=EXPECTED or len(clay)!=1:
            raise ValueError("GLB mesh, clay or physical transmission count")
        pbr=clay[0]["pbrMetallicRoughness"]
        if "baseColorTexture" not in pbr or "metallicRoughnessTexture" not in pbr or "normalTexture" not in clay[0]:
            raise ValueError("GLB clay requires real color, roughness, and tangent normals")
        if len(q.get("images",[]))<3 or any("bufferView" not in i for i in q["images"]):
            raise ValueError("GLB ceramic images should be embedded")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        d["glb_independent_glass_water_and_clay_pbr"]=True
    print("H052 QA "+json.dumps(d),flush=True)

def plant(c):
    shell,_=mat("Photo only • dark desaturated jade pot",.729,(.115,.175,.146))
    soil,_=mat("Photo only • cool cocoa soil",.9,(.102,.075,.063))
    grit1,_=mat("Photo only • dark aged bark",.925,(.132,.095,.066))
    grit2,_=mat("Photo only • pale sand in coco mulch",.873,(.202,.153,.118))
    stalk,_=mat("Photo only • blue-green leaf tubing",.57,(.132,.207,.109))
    green,_=mat("Photo only • modest waxy leaf",.444,(.128,.249,.13))
    vein,_=mat("Photo only • light sage fine veins",.568,(.216,.326,.158))
    xy=(-4.,-8.1)
    turn(c,"Photo only open ceramic floor pot",
         ((52.9,.14),(59.8,2.87),(67.42,10.1),(79.7,49.2),(89.32,85.36),
          (90.76,101.7),(89.8,104.4),(88.26,105.52),(83.83,105.52),(82.39,103.44),
          (81.68,89.2),(74.36,54.32),(62.43,14.86),(53.33,8.51)),shell,xy=xy)
    turn(c,"Photo only physical soil mounting plane",
         ((50.,8.2),(64.2,29.7),(72.3,54.2),(78.7,80.34),
          (80.6,91.53),(78.58,93.17),(68.02,94.03),(52.3,95.12),(30.54,94.74)),soil,xy=xy)
    rnd=np.random.default_rng(5251)
    for i in range(62):
        t=rnd.uniform(0.,math.tau);rho=rnd.uniform(1.,76.);x=xy[0]+rho*math.cos(t);y=xy[1]+rho*math.sin(t)
        if math.hypot(x-51.,y-13.7)<20.:continue
        z=np.interp(rho,[0.,30.54,52.3,68.02,78.58],[94.74,94.74,95.12,94.03,93.17])
        r=rnd.uniform(.45,2.1);ha=rnd.uniform(.36,1.3)
        turn(c,"Photo only cocoa soil chip "+str(i),((.65*r,z-.35),(r,z+.19*ha),
             (.62*r,z+.68*ha),(.32*r,z+ha)),grit1 if i%3 else grit2,seg=10,xy=(x,y))
    q=[(-25.,-32.,93.),(-23.67,-32.14,117.4),(-28.01,-37.65,153.52),(-35.21,-44.06,201.34),
       (-42.2,-45.07,241.4),(-48.83,-44.88,271.8)]
    pipe(c,"Photo only distinct young stem",q,2.43,stalk,True)
    for i,(k,end,w) in enumerate(((1,(-76.1,-17.,146.4),19.1),(2,(-105.7,-43.1,188.2),19.65),
          (2,(-8.86,-26.36,188.42),13.35),(3,(-101.93,-63.2,230.01),16.7),
          (4,(-76.34,-32.8,270.18),18.64),(5,(-53.03,-40.32,304.62),11.24))):
        a=q[k];b=tuple(.68*x+.32*y for x,y in zip(a,end))
        pipe(c,"Photo only branch "+str(i),[a,b],1.14,stalk,False)
        leaf(c,"Photo only darker opposing foliage "+str(i),b,end,w,green,vein)

def stage(sc,view):
    c=collection("Photo only • Fen planting and blue-slate tabletop",sc.collection)
    back,_=mat("Photo only • dusky mineral denim wall",.817,(.101,.139,.160))
    floor,_=mat("Photo only • weathered dark neutral tabletop",.825,(.15,.15,.134))
    coat_rect(c,"Photo only matte wall",-621.,621.,-434.,-414.,-5.,670.,back,r=6.8,ed=0.)
    coat_rect(c,"Photo only muted tabletop",-826.,826.,-589.,538.,-22.,-.19,floor,r=8.9,ed=0.)
    if view in ("installed","refill"):plant(c)

def pose_hero(sc):
    q=[o for o in sc.objects if o.type=="MESH"]
    ends=[[(o.matrix_world@v.co).copy() for v in o.data.vertices] for o in (sc.objects[CN],sc.objects[GL])]
    def floor(ps,t):return min(p.y*math.sin(t)+p.z*math.cos(t) for p in ps)
    aa,bb=math.radians(68.),math.radians(92.)
    if (floor(ends[0],aa)-floor(ends[1],aa))*(floor(ends[0],bb)-floor(ends[1],bb))>=0.:
        raise ValueError("hero physical tangencies not bracketed")
    for _ in range(34):
        t=(aa+bb)*.5
        if floor(ends[0],t)>floor(ends[1],t):bb=t
        else:aa=t
    tr=Matrix.Rotation(math.radians(47.),4,"Z")@Matrix.Rotation((aa+bb)*.5,4,"X")
    low=min((tr@o.matrix_world@v.co).z for o in q for v in o.data.vertices)
    return Matrix.Translation(Vector((-.087,.072,.00014-low)))@tr

def presentation(sc,view):
    q=[o for o in sc.objects if o.type=="MESH"]
    if view=="hero":
        m=pose_hero(sc)
        for o in q:o.matrix_world=m@o.matrix_world
        # The original sealed pose is preserved; never keep an upright-fluid plane
        # rigidly rotated in a toppled bottle for photography.
        water=sc.objects.get(W)
        if water is not None:
            bpy.data.objects.remove(water,do_unlink=True)
    elif view in ("installed","refill"):
        shift=Matrix.Translation(Vector((.051,.0137,.023)))
        for o in q:
            if view=="refill" and o.name in {CP,UP,MARK}:
                o.matrix_world=Matrix.Translation(Vector((-.039,-.005,.048)))@shift@o.matrix_world
            else:o.matrix_world=shift@o.matrix_world
    elif view=="feed":
        for o in q:
            if o.name==W:bpy.data.objects.remove(o,do_unlink=True);continue
            dz=.039 if o.name in {GL,CP,UP,MARK} else (.013 if o.name in {AD,LC} else 0.)
            o.matrix_world=Matrix.Translation(Vector((0.,0.,dz)))@o.matrix_world
    bpy.context.view_layer.update()

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;presentation(sc,a.view);stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=15;sc.cycles.transmission_bounces=12
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.81 if a.view=="hero" else .90))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.19
    sc.world=bpy.data.worlds.new("Photo only • dim cool wall fill");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.456,.533,.593,1.)
    bg.inputs["Strength"].default_value=.30
    for label,p,w,ws,hs,col,look in (
        ("Broad warm grazing key",(-.193,.198,.347),8.06,.120,.251,(1.,.854,.748),(0.,.012,.133)),
        ("Cool narrow glass-side strip",(.188,.079,.286),4.13,.060,.245,(.822,.918,1.),(.02,.012,.145)),
        ("Warm tungsten wet rim",(.107,-.146,.323),5.85,.094,.226,(1.,.921,.803),(.03,.009,.163)),
        ("Diffuse clay front fill",(.031,.231,.103),1.17,.084,.115,(.946,.944,.925),(0.,.01,.111))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="hero":pos,look,zoom=(.034,.128,.384),(.004,-.012,.038),.337
    elif a.view=="detail":pos,look,zoom=(.058,.207,.191),(0.,.0,.130),.157
    elif a.view=="feed":pos,look,zoom=(.078,.212,.236),(0.,.0,.112),.176
    elif a.view=="refill":pos,look,zoom=(.082,.292,.435),(.042,.01,.281),.177
    else:pos,look,zoom=(.119,.408,.331),(-.007,-.013,.154),.356
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
