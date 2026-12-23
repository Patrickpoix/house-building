"""H100 / Acorn Sill. Original pressed cork yoga support block.

An intentionally original gentle warm profile made from five mating sections
of agglomerated cork, including a tinted middle band and genuinely rounded
continuous arrises. Pose views show three different dry geometric elevations;
no treatment, practice recommendation, load or safety statement is made.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H100"
REFS=("https://www.manduka.com/products/cork-yoga-block",
      "https://www.manduka.com/products/lean-cork-yoga-block",
      "https://eu.manduka.com/collections/all/products/cork-yoga-block")
VIEWS=("hero","flat","side","tall","arris","laminate","face","sole")
HX=114.29;HY=75.12;H=96.25;R=8.83;ROLL=9.75;RT=1.11
CUT=(0.,16.20,38.82,43.21,73.60,H)
NAMES=("01 Light warm cork slightly dense formed lower plinth",
       "02 Honey cork differentiated fine lower middle layer",
       "03 Olive resin-tinted soft cork signature middle ply",
       "04 Amber cork upper middle compressed slab",
       "05 Light warm cork closed rounded main upper face")
EXPECTED=len(NAMES)

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=VIEWS,default="hero")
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



def outward(n,V,F,U):
    # Establish one coherent orientation per closed component, then use its
    # signed tetrahedral sum after the world-axis/reflection mapping.
    # Reverse corresponding UV loops as well; there is no normal-only fix.
    edges={};adj=[[] for _ in F]
    for i,q in enumerate(F):
        for a,b in zip(q,q[1:]+q[:1]):
            if a==b:raise ValueError("collapsed face edge "+n)
            e=(min(a,b),max(a,b))
            edges.setdefault(e,[]).append((i,a<b))
    for p in edges.values():
        if len(p)!=2:raise ValueError("nonmanifold generator edge "+n)
        (i,a),(j,b)=p
        adj[i].append((j,a==b));adj[j].append((i,a==b))
    A=np.asarray(V,dtype=np.float64);flags={}
    for i in range(len(F)):
        if i in flags:continue
        flags[i]=False;queue=[i]
        for j in queue:
            for k,swap in adj[j]:
                wanted=bool(flags[j]^swap)
                if k not in flags:flags[k]=wanted;queue.append(k)
                elif flags[k]!=wanted:raise ValueError("nonorientable generator "+n)
        start=A[F[i][0]];vol0=[]
        for j in queue:
            p=A[list(F[j])]-start
            a,b=np.cross(p[1:-1],p[2:]),p[0]
            vol0.append(float(np.sum(a@b))*(-1. if flags[j] else 1.))
        vol=math.fsum(vol0)
        if abs(vol)<1.e-6:raise ValueError("zero oriented generator volume "+n)
        if vol<0.:
            for j in queue:flags[j]=not flags[j]
    return ([tuple(q[::-1] if flags[i] else q) for i,q in enumerate(F)],
            [tuple(q[::-1] if flags[i] else q) for i,q in enumerate(U)])

def faces_to_uv(V,F,s=113.):
    out=[]
    for q in F:
        a=np.asarray([V[k] for k in q]);b=np.sum(np.cross(a,np.roll(a,-1,axis=0)),axis=0)
        # Seam-free face islands; choose a physical-size projection with nonzero area.
        if abs(b[2])>=max(abs(b[0]),abs(b[1])):i,j=0,1
        elif abs(b[1])>abs(b[0]):i,j=0,2
        else:i,j=1,2
        out.append(tuple((.5+float(a0[i])/s,.5+float(a0[j])/s) for a0 in a))
    return out
def mesh(c,n,V,F,m,uv=None,smooth=False,flags=None,panel_side=None):
    # Native build orients closed pressed layers consistently. The caps
    # remain planar; only the surrounding real eased bands are smoothed.
    U=faces_to_uv(V,F) if uv is None else uv
    Q,U=outward(n,V,F,U)
    me=bpy.data.meshes.new(n+" / mm authored editable")
    me.from_pydata([tuple(float(t)*.001 for t in p) for p in V],[],Q);me.update()
    for mm in (m if flags is not None else (m,)):me.materials.append(mm)
    L=me.uv_layers.new(name="UVMap")
    for p,W in zip(me.polygons,U,strict=True):
        for i,w in zip(p.loop_indices,W,strict=True):L.data[i].uv=w
        p.use_smooth=bool(p.index<panel_side if panel_side is not None else smooth and len(p.vertices)==4)
        if flags is not None:p.material_index=int(flags[p.index])
    o=bpy.data.objects.new(n,me);c.objects.link(o)
    return o




def rg(z):
    h=min(float(z),H-float(z))
    x=min(1.,h/ROLL)
    if x==0.:return RT
    return RT+(R-RT)*math.sqrt(1.-(1.-x)**2)
def contour(r):
    X=HX-R;Y=HY-R;A=[]
    for i,(x,y) in enumerate(((X,Y),(-X,Y),(-X,-Y),(X,-Y))):
        for t in np.linspace(i*math.pi*.5,(i+1)*math.pi*.5,19):
            A.append((x+r*math.cos(t),y+r*math.sin(t)))
    return np.asarray(A)
def panel(c,n,Z,m):
    P=np.array([contour(rg(z)) for z in Z])
    J,K,_=P.shape;V=[(float(x),float(y),float(z)) for p,z in zip(P,Z,strict=True) for x,y in p]
    F=[];U=[];A=P[0]
    D=np.linalg.norm(np.roll(A,-1,axis=0)-A,axis=1)
    T=np.r_[0.,np.cumsum(D)]
    for j in range(J-1):
        for i in range(K):
            a=(i+1)%K
            F.append((j*K+i,j*K+a,(j+1)*K+a,(j+1)*K+i))
            U.append(tuple((T[k]/T[-1]*1.85,float(Z[t])/H*.61) for k,t in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))))
    C=(tuple(range(K-1,-1,-1)),tuple((J-1)*K+i for i in range(K)))
    F.extend(C)
    for q in C:U.append(tuple((V[i][0]/221.+.53,V[i][1]/151.+.55) for i in q))
    return mesh(c,n,V,F,m,U,smooth=False,panel_side=(J-1)*K)
def product(c,M):
    m=(M[0],M[1],M[3],M[2],M[0])
    Z=[0.,.071,.152,.290,.421,.601,.889,1.19,1.56,2.01,2.54,3.18,3.91,4.74,5.71,
       6.82,7.95,8.91,9.40,9.75,12.4]
    Zn=[H-z for z in reversed(Z)]
    for j,(n,matl) in enumerate(zip(NAMES,m,strict=True)):
        q=([z for z in Z if CUT[j]<z<CUT[j+1]] if j==0 else
           [z for z in Zn if CUT[j]<z<CUT[j+1]] if j==4 else [])
        panel(c,n,[CUT[j],*q,CUT[j+1]],matl)
def bx(c,n,x,y,z,r,m):
    V,F,U=blank(rounded(x[0],x[1],y[0],y[1],r),flat(z[0]),flat(z[1]))
    return mesh(c,n,V,F,m,U)


def pbr(N,k):
    rng=np.random.default_rng(771188+39031*k);U=np.arange(N)/N
    X,Y=np.meshgrid(U,U);q=68.+k*3;Q=int(q);x=X*q;y=Y*q
    ix=np.floor(x).astype(int);iy=np.floor(y).astype(int)
    J=rng.random((Q,Q,3))
    M=np.full_like(X,20.);S=np.full_like(X,20.);K=np.zeros_like(X)
    # Tile-periodic soft agglomerated cork grains. Tiny darker grooves
    # follow genuine mottled cell borders, not a covering dot screen.
    for i in (-1,0,1):
        for j in (-1,0,1):
            z=J[(iy+j)%Q,(ix+i)%Q]
            v=(ix+i+.17+.67*z[:,:,0]-x)**2+(iy+j+.17+.67*z[:,:,1]-y)**2
            c=v<M
            S=np.where(c,M,np.minimum(S,v))
            M=np.minimum(M,v);K=np.where(c,z[:,:,2],K)
    b=lattice(rng,8,N);c=lattice(rng,111,N);d=lattice(rng,251,N)
    E=np.exp(-10.3*np.maximum(0.,np.sqrt(S)-np.sqrt(M)))
    F=np.maximum(0.,.48*c+.68*d-.39)
    C=((.677,.490,.303),(.634,.423,.253),(.714,.504,.315),(.465,.393,.241))[k]
    G=.152*(K-.52)+.092*b+.115*c+.066*d-.132*E-.070*F**1.2
    h=.208*G;dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.966+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(j,0.,1.).astype(np.float32) for j in (rgb,nm)]

def materials(out):
    a=mapped(out,"H100 light natural blended pressed warm cork cap",.863,(.677,.490,.303),0)
    b=mapped(out,"H100 honey brown softly grained compressed cork",.868,(.634,.423,.253),1)
    c=mapped(out,"H100 warm amber central shallow cork grains",.848,(.714,.504,.315),2)
    d=mapped(out,"H100 smoke-olive brown pressed cork orientation lamella",.883,(.465,.393,.241),3)
    return a,b,c,d

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H100_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H100 Acorn Sill "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.589
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m



def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H100 Acorn Sill • original three-height pressed cork block",sc.collection)
    c["references"]=list(REFS);c["scope"]="Five distinct warm pressed layers and real all-around eased edges. Different dry geometric elevations are illustrated only in photography. No performance, health or load rating."
    product(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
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

def hit(ray,n,p,d,l=19.):
    q=ray(n,tuple(p),tuple(d),l)
    if q is None:raise ValueError("must hit real solid "+n)
    return np.asarray(q)
def check(n,v,a,e):
    if abs(v-a)>e:raise ValueError(f"{n}: {v:.8f} not {a:.8f} ± {e:.8f} mm")
def proof(W,ray):
    gaps=[];flat=[]
    for i,z in enumerate(CUT[1:-1]):
        A=W[NAMES[i]];B=W[NAMES[i+1]]
        P=A[abs(A[:,2]-z)<.0004]
        Q=B[abs(B[:,2]-z)<.0004]
        if len(P)!=len(Q) or len(P)!=76:
            raise ValueError("entire dual mating boundary loop missing")
        ea=np.sort(P[:,0]);eb=np.sort(Q[:,0])
        if np.max(abs(ea-eb))>.00003 or np.max(abs(np.sort(P[:,1])-np.sort(Q[:,1])))>.00003:
            raise ValueError("the cork slabs must share the actual full interface")
        for x in (-66.62,1.79,66.46):
            for y in (-37.5,.72,37.41):
                a=hit(ray,NAMES[i],(x,y,z+.62),(0.,0.,-1.))
                b=hit(ray,NAMES[i+1],(x,y,z-.61),(0.,0.,1.))
                check("true dry press interface heights",a[2],z,.00025)
                check("true dry press interface gap",a[2]-b[2],0.,.00009)
                gaps.append(a[2]-b[2])
    P=np.concatenate(list(W.values()))
    Z=np.ptp(P,axis=0);foot=[];bevel=[];press=[]
    for j,width in enumerate((2.*HX,2.*HY,H)):
        check("actual compact three distinct geometric heights",Z[j],width,.00017)
        axes=[k for k in range(3) if k!=j]
        for s in (-1,1):
            z=float(P[:,j].max() if s==1 else P[:,j].min())
            F=P[np.abs(P[:,j]-z)<.00014][:,axes]
            if len(F)<22:raise ValueError("there must be a real resting face in all three orientations")
            q=np.ptp(F,axis=0)
            if min(q/Z[axes])<.73:raise ValueError("measured full face support envelope too small")
            foot.append(list(map(lambda v:round(v,6),q)))
    for j,k in ((0,1),(1,0)):
        h=(HX,HY)[j]
        for l in (0,1):
            n=NAMES[0 if l==0 else -1]
            for v in (.071,.601,2.54,5.71,8.91,9.75):
                y=(H-v if l==1 else v);d=np.eye(3)[j]
                for s in (1,-1):
                    a=np.array((0.,0.,y));a[j]=s*(h+5.);a[k]=1.77
                    w=hit(ray,n,a,-s*d)
                    q=h-abs(w[j]);bevel.append(q)
                    check("real edge rollover cross section",q,R-rg(y),.0020)
    for x in (-65.65,.87,66.32):
        for y in (-34.42,.84,35.17):
            a=hit(ray,NAMES[0],(x,y,-2.48),(0.,0.,1.),16.)
            b=hit(ray,NAMES[-1],(x,y,H+4.32),(0.,0.,-1.),16.)
            check("actual broad support compress surfaces are level",b[2]-a[2],H,.00013)
            press.append(b[2]-a[2])
    return {"separate_registered_pressed_cork_sections":len(W),
            "three_distinct_unloaded_height_options_mm":[round(float(Z[i]),6) for i in (2,1,0)],
            "measured_flat_contact_envelopes_both_faces_per_axis_mm":foot,
            "four_actual_mating_interfaces_and_ray_counts":[4,len(gaps)],
            "max_actual_dry_interfaces_mm":round(max(map(abs,gaps)),8),
            "actual_corner_rounddowns_range_mm":[round(min(bevel),6),round(max(bevel),6)],
            "true_contact_plane_parallel_samples":len(press),"unloaded_geometry_not_safety_or_health_validation":True}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=set(NAMES) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("only exact independent molded cork sections")
    W={};A=[]
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            v0=min((f.calc_area() for f in b.faces),default=0.)
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if e or v<=0. or v0<1.e-14 or not o.data.uv_layers or E!=2:
                raise ValueError(f"{n}: open={e}, volume={v}, face={v0}, UV={len(o.data.uv_layers)}, Euler={E}")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            A.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":A,"actual_mating_faces_and_orientations":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)), "passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H100 Acorn Sill")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H100 QA "+json.dumps(R),flush=True)





CAM={
 "hero":((.393,-.457,.378),(.003,-.001,.048),.371,.780),
 "flat":((.302,-.368,.331),(.000,.000,.049),.345,.748),
 "side":((.337,-.541,.340),(.000,-.049,.074),.357,.823),
 "tall":((.271,-.487,.335),(-.048,-.001,.114),.347,.961),
 "arris":((.208,-.227,.260),(.092,-.051,.080),.172,.824),
 "laminate":((.159,-.358,.143),(.025,-.057,.041),.246,.767),
 "face":((.176,-.211,.307),(.032,.008,.071),.235,.866),
 "sole":((.334,-.444,.356),(.000,.001,.047),.369,.772)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    f={"side":("X",math.pi*.5),"tall":("Y",-math.pi*.5),"sole":("X",math.pi)}
    if v not in f:return
    axis,r=f[v]
    M=Matrix.Rotation(r,4,axis)
    z=min((M@o.matrix_world@p.co).z for o in O.values() for p in o.data.vertices)
    for o in O.values():o.matrix_world=tr(0.,0.,-1000.*z)@M@o.matrix_world
def photo(c,v):
    p=mat("Photo only contrasting quiet gray-green reading room clay surface",.913,(.159,.177,.132))[0]
    w=mat("Photo only soft shadowed muted moss wall",.896,(.174,.187,.145))[0]
    gr=mat("Photo only tiny neutral scale sample molding",.932,(.267,.223,.155))[0]
    bx(c,"Photo only dried warm green microcement floor",(-1870.,2010.),(-1660.,2050.),(-23.,-.066),44.,p)
    bx(c,"Photo only remote darker sage backdrop",(-1710.,1890.),(459.,508.),(-.33,1275.),18.,w)
    if v=="tall":
        for i in range(6):
            a=136.5+i*11.1
            bx(c,"Photo only small ground-distance inset line "+str(i),(a,a+1.27),
               (-39.,-30.4),(-.08,.063),.31,gr)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm muted room and geometric contact only",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.13
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("warm broad side window across real rounded cork edges",(-.279,-.493,.456),73.3,.254,.337,(1.,.904,.785),(-.017,-.007,.056)),
        ("raking softly cool light reveals natural cork pores",(.337,-.247,.222),28.8,.122,.255,(.837,.919,1.),(.032,-.016,.058)),
        ("muted late afternoon fill alongside the continuous beveled rim",(-.047,.354,.404),49.5,.249,.277,(1.,.933,.833),(.021,.007,.061)),
        ("low and warm ambient under the solid shape",(.034,-.369,.107),8.4,.189,.241,(.961,.913,.825),(.014,-.052,.047))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
