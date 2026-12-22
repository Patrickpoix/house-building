"""H080 • Fieldfold original rigid jigsaw puzzle keeper board.
References cover the real dedicated puzzle role, separate felt-lined drawers and
protective cover; all aprons, joint details, proportion and photo art are original.
The unfinished scenic jigsaw and the individual cut pieces are photography only.
No games, instructions, certification or weight claims are shipped in the model.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h009_city_stroller import pipe

ID="H080"
REFS=("https://www.bitsandpieces.com/products/felt-puzzle-plateau-board-and-organizer",
      "https://www.coopersofstortford.co.uk/images/pdf/G721i.pdf",
      "https://media.jigthings.com/Jigthings-leaflet.pdf")
VIEWS=("hero","working","sort","track","covered","cover","underside","empty")
X=361.75;Y=255.2;BED=41.97;RIM=50.69;DECK=41.26
CX=181.45;CY=118.;D=170.;DRAWER_Z=14.91
PULL0=169.25;PULL1=180.15;SLIDE_MIN=10.96;SLIDE_MAX=18.82
TONGUE0=11.31;TONGUE1=17.77;TONGUE_Y0=103.59;TONGUE_Y1=107.45;TRACK_WALL=108.22
MAX_TRAVEL=286.;STOCK=36.58
BRIM=("Frame_North_low_retaining_lip","Frame_South_low_retaining_lip","Frame_Left_low_retaining_lip","Frame_Right_low_retaining_lip")
LP=("Frame_Felt_inset_fiber_puzzle_work_field","Frame_Top_birch_field_substrate","Frame_Underbody_lower_shallow_wood_deck")
PULLS=("Biscuit","Brick","Moss","Smoke")
STAMPS=("Cover_Flax_cotton_outer_with_soft_liner","Cover_Padded_undertop_layer")

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","working","sort","track","covered","cover","underside","empty"),default="hero")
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

def geom(c,n,v,f,uv,m,fn=None):
    return solid(n,v if fn is None else [fn(*p) for p in v],f,uv,m,c,(0.,0.))
def block(c,n,x0,x1,y0,y1,z0,z1,r,m):
    return geom(c,n,*blank(rounded(x0,x1,y0,y1,r),flat(z0),flat(z1)),m)
def put(o,x,y,z=0.):
    o.location=(float(x)/1000.,float(y)/1000.,float(z)/1000.)
    return o
def d_name(j,n):
    return "D"+str(j)+"_"+PULLS[j]+"_"+n
def rail_name(k,s,which):
    return "Frame_Track_"+str(k)+("_N_" if s==1 else "_S_")+which
def tray_origin(k):
    return (CX*(-1 if k<2 else 1),CY*(-1 if k%2==0 else 1))
def tray_sign(k):
    return -1 if k<2 else 1
def ear_loop():
    edge=[(-104.3,12.05),(104.3,12.05),(104.3,25.26),(102.47,27.16),(33.95,27.16)]
    for i in range(19):
        d=i/18.;y=33.95*(1.-2.*d);z=27.16-8.81*math.sin(math.pi*d)**.82
        edge.append((y,z))
    edge.extend([(-102.47,27.16),(-104.3,25.26)])
    return edge[:5]+edge[6:]
def tray(c,k,m):
    case,wood,felt,cloth,edge,foot,copper=m[:7];dye=m[7+k]
    C=tray_origin(k);S=tray_sign(k);A=[]
    def B(n,x0,x1,y0,y1,z0,z1,r,col):
        o=block(c,d_name(k,n),x0,x1,y0,y1,z0,z1,r,col);A.append(o);return o
    B("Birch_thin_full_base",-D,D,-102.8,102.8,11.56,14.22,1.96,case)
    B("Felt_sorting_liner",-166.82,166.82,-100.79,100.79,14.16,DRAWER_Z,2.06,dye)
    for i,q in enumerate((-1.,1.)):
        u,v=sorted((q*100.61,q*104.24))
        B("Individual_edge_rail_"+str(i),-D,D,u,v,12.91,25.52,1.07,wood)
        a,b=sorted((q*TONGUE_Y0,q*TONGUE_Y1))
        B("Independent_sliding_tongue_"+str(i),-157.6,157.6,a,b,TONGUE0,TONGUE1,.63,edge)
        B("Small_flush_riveted_dowel_cap_"+str(i),-25.,-21.,u,v,25.48,25.72,.29,copper)
    a,b=sorted((-S*(D-4.24),-S*D))
    B("Closed_inner_back_wall",a,b,-100.84,100.84,13.46,25.28,1.24,wood)
    # The sleeve has a physically machined shallow finger opening across its upper edge.
    a,b=sorted((S*PULL0,S*PULL1))
    o=geom(c,d_name(k,"True_crescent_cutout_pull"),*blank(ear_loop(),flat(a),flat(b)),dye,lambda y,z,x:(x,y,z));A.append(o)
    B("Independent_flush_front_ash_edge",a,b,-100.2,100.2,11.39,12.72,.39,wood)
    for o in A:put(o,*C)
    return A
def house(c,m):
    case,wood,felt,cloth,edge,foot,copper=m[:7]
    B=lambda n,x0,x1,y0,y1,z0,z1,r,col:block(c,n,x0,x1,y0,y1,z0,z1,r,col)
    B(LP[0],-345.67,345.67,-240.21,240.21,41.18,BED,4.02,felt)
    B(LP[1],-X,X,-Y,Y,34.45,DECK,6.28,case)
    B(LP[2],-358.23,358.23,-251.66,251.66,2.52,8.38,5.29,wood)
    for i,(a,b) in enumerate(((240.02,Y),(-Y,-240.02))):
        B(BRIM[i],-X+3.94,X-3.94,a,b,40.94,RIM,3.05,wood)
    for i,(a,b) in enumerate(((-X,-345.43),(345.43,X))):
        B(BRIM[2+i],a,b,-242.21,242.21,40.94,RIM,3.04,wood)
    for i,(a,b) in enumerate(((233.84,253.51),(-253.51,-233.84))):
        B("Frame_stiff_behind_wall_"+str(i),-358.6,358.6,a,b,7.92,35.28,3.42,case)
        B("Frame_burnished_lower_apron_inlay_"+str(i),-340.34,340.34,a,b,11.88,12.32,.92,copper)
    B("Frame_center_substrate_bridge_and_drawer_stop",-7.36,7.36,-235.83,234.17,7.91,35.14,2.82,case)
    for k,CY0 in enumerate((-CY,CY)):
        for s in (-1,1):
            a,b=sorted((CY0+s*104.66,CY0+s*113.45))
            u,v=sorted((CY0+s*TRACK_WALL,CY0+s*115.51))
            B(rail_name(k,s,"Hard_lower_runner"),-355.47,355.47,a,b,8.23,SLIDE_MIN,.48,edge)
            B(rail_name(k,s,"Captured_top_rail"),-355.47,355.47,a,b,SLIDE_MAX,21.61,.48,edge)
            B(rail_name(k,s,"Fixed_vertical_separator"),-355.57,355.57,u,v,8.19,34.83,.47,case)
    for i,(x,y) in enumerate(((-320.37,-218.51),(320.37,-218.51),(-320.37,218.51),(320.37,218.51))):
        B("Frame_independent_nonscratch_foot_"+str(i),x-19.8,x+19.8,y-11.58,y+11.58,0.,2.64,4.2,foot)
    for i,x in enumerate((-339.4,339.4)):
        B("Frame_underlying_long_birch_stiffening_slat_"+str(i),x-4.3,x+4.3,-227.51,227.51,1.58,2.62,.73,case)


CW=358.68;CH=252.37
def sag(x,y):
    e=max(0.,1.-(x/CW)**2)*max(0.,1.-(y/CH)**2)
    return 50.74-e*(.68+.183*math.cos(x*.019)*math.cos(y*.021))
def textile_mesh(w,h,nx,ny,off,th):
    V=[];F=[];UV=[]
    def xy(i,j):
        x=w*(2*i/nx-1.);y=h*(2*j/ny-1.)
        if i in (0,nx) and j in (0,ny):
            x-=math.copysign(1.62,x);y-=math.copysign(1.62,y)
        return x,y
    for k in (0,1):
        for i in range(nx+1):
            for j in range(ny+1):
                x,y=xy(i,j);V.append((x,y,sag(x,y)+off+k*th))
    K=(nx+1)*(ny+1)
    def face(f):
        p=tuple(f);F.append(p);UV.append(tuple((.5+V[k][0]/(2*w),.5+V[k][1]/(2*h)) for k in p))
    for i in range(nx):
        for j in range(ny):
            a=i*(ny+1)+j;b=(i+1)*(ny+1)+j
            face((a,a+1,b+1,b));face((a+K,b+K,b+K+1,a+K+1))
    P=[i*(ny+1) for i in range(nx+1)]+[nx*(ny+1)+j for j in range(1,ny+1)]+[
        i*(ny+1)+ny for i in range(nx-1,-1,-1)]+list(range(ny-1,0,-1))
    for i,a in enumerate(P):
        b=P[(i+1)%len(P)];face((a,b,b+K,a+K))
    return V,F,UV
def elastic(c,n,x,y,z,sg,m):
    P=[(0.,z),(.99,z+.42),(5.18,z+.37),(6.89,z-.64),(7.72,z-2.25),(7.73,z-11.2),
       (6.68,z-11.81),(5.63,z-11.16),(5.79,z-2.54),(4.67,z-1.39),(0.,z-1.37)]
    return geom(c,n,*blank(P,flat(y-10.5),flat(y+10.5)),m,lambda X,Z,Y:(x+sg*X,Y,Z))
def cover(c,m):
    case,wood,felt,cloth,edge,foot,copper=m[:7]
    geom(c,STAMPS[0],*textile_mesh(CW,CH,38,28,.74,1.12),cloth)
    geom(c,STAMPS[1],*textile_mesh(CW-1.45,CH-1.47,36,26,.0,.78),felt)
    for q in (-1,1):
        for bit in (0,1):
            P=[]
            for k in range(33):
                t=2*k/32-1.
                x,y=(q*(CW-1.02),t*(CH-1.81)) if bit==0 else (t*(CW-1.81),q*(CH-1.02))
                P.append((x,y,sag(x,y)+1.02))
            pipe(c,"Cover_Coarse_braided_bound_edge_"+str(bit)+"_"+str(q),list(P),1.28,edge,False,(0.,0.,1.))
    for i,(x,y) in enumerate(((-CW+2.1,-213.83),(-CW+2.1,213.83),(CW-2.1,-213.83),(CW-2.1,213.83))):
        elastic(c,"Cover_Independent_lower_grip_elastic_"+str(i),x,y,52.18,math.copysign(1.,x),edge)
        geom(c,"Cover_Visible_heavy_baste_patch_"+str(i),
             *textile_mesh(7.42,13.06,8,8,.0,.84),cloth,
             lambda u,v,z:(x+u*.81-math.copysign(7.45,x),y+v,sag(x,y)+1.9+(z-sag(u,v))))
    for i,x in enumerate((275.7,283.4)):
        p=((x-6.7,-210.0,52.69),(x+4.1,-208.64,52.69),(x+4.15,-222.6,52.69),(x-6.2,-225.36,52.69))
        pipe(c,"Cover_Foldmark_stitched_geometric_mark_"+str(i),p,.66,copper,True,(0.,0.,1.))

def pbr(N,i):
    a=np.random.default_rng(801519+i*113);x,y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    q=lattice(a,7,N);r=lattice(a,30,N);s=lattice(a,82,N);t=lattice(a,182,N)
    if i in (0,1):
        phase=52*y+.972*q+.39*r+.13*np.sin(2*math.pi*x)
        d=.099*np.sin(2*np.pi*phase)+.042*np.sin(4*np.pi*phase)+.060*s+.024*t
        base=np.asarray((.528,.355,.244) if i==0 else (.666,.471,.308))
    elif i in (2,3):
        h=2*math.pi*(101.*x+.162*q+.051*r);j=2*math.pi*(117.*y+.084*q+.049*s)
        d=(np.cos(h)+np.cos(j))*(.057 if i==3 else .036)+.031*s+.025*t+.041*q
        base=np.asarray((.238,.346,.292) if i==2 else (.576,.486,.364))
    else:raise ValueError("H080 editable material type")
    height=d*.34;dy,dx=np.gradient(height)
    L=np.sqrt(1.+(dx*5.7)**2+(dy*5.7)**2)
    norm=np.stack((.5-2.85*dx/L,.5+2.85*dy/L,.5+.5/L),axis=-1)
    rgb=base[None,None,:]*(.979+d[:,:,None])
    return [np.clip(z,0.,1.).astype(np.float32) for z in (rgb,norm)]
def mapped(out,n,p,c,i):
    m,b=mat(n,p,c);T0=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for k,a in zip(("BaseColor","Normal"),pbr(1024,i)):
            f=Path(t)/("H080_"+str(i)+"_"+k+".png");png(f,a)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H080 Fieldfold "+str(i)+" "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T0.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T0.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T0.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.58
    T0.links.new(nd[1].outputs["Color"],q.inputs["Color"]);T0.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    prep=[mapped(out,n,r,c,i) for i,(n,r,c) in enumerate((
        ("H080 maple veneer substrate and aprons",.464,(.528,.355,.244)),
        ("H080 warm almond grain solid rails",.477,(.666,.471,.308)),
        ("H080 deep warm forest green fine puzzle baize",.803,(.238,.346,.292)),
        ("H080 oatmeal gingery soft woven reversible cover",.793,(.576,.486,.364))))]
    prep.extend(mat("H080 "+n,r,c,m)[0] for n,r,c,m in (
        ("worn dark walnut running channel and cover trim",.556,(.182,.136,.102),.01),
        ("grip rubber nonmarking black tea",.729,(.066,.058,.043),.01),
        ("antiqued copper low contrast stitched trim",.422,(.394,.247,.127),.49),
        ("biscuit drawer label and linen",.651,(.52,.346,.174),.0),
        ("brick rust drawer label and linen",.654,(.42,.188,.133),.0),
        ("moss green drawer label and linen",.662,(.23,.349,.244),.0),
        ("smoke lavender gray drawer label and linen",.667,(.294,.265,.306),.0)))
    return prep
def product(c,m):
    house(collection("01 • Rigid maple board low edge and four real open guideways",c),m)
    for k in range(4):tray(collection("02 • "+PULLS[k]+" separate removable shallow sorting drawer",c),k,m)
    cover(collection("03 • Removable subtly padded woven cover and elastic corners",c),m)


EXPECTED=90
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H080 Fieldfold • protected jigsaw work board",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original compact physical jigsaw keeper, four separate felt-lined drawers, fitted elastic cloth cover. No puzzle or scene props exported."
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







def inspect_geometry(ray):
    down=(0.,0.,-1.);up=(0.,0.,1.)
    def hit(n,p,d,k,z,t=.019,L=45.):
        q=ray(n,p,d,L)
        if q is None:raise ValueError(n+" actual target surface missing")
        close(q[k],z,t,n+" physical target")
        return q
    for x,y in ((.3,.1),(-318.4,216.75),(317.3,-217.39),(10.,232.1)):
        hit(LP[0],(x,y,55.),down,2,BED,.021)
    for j,(x,y) in enumerate(((11.,244.3),(12.,-243.82),(-353.4,-8.13),(353.25,13.87))):
        hit(BRIM[j],(x,y,56.),down,2,RIM)
    for x,y in ((.21,.37),(-288.2,159.45),(309.52,-189.1)):
        w=hit(STAMPS[1],(x,y,44.5),up,2,sag(x,y),.031)
        if w[2]-(BED+2.36)<5.2:raise ValueError("protective cover presses through original jigsaw witness thickness")
    for i,(x,y) in enumerate(((-319.61,-218.31),(320.65,-218.1),(-320.17,218.73),(320.87,218.79))):
        hit("Frame_independent_nonscratch_foot_"+str(i),(x,y,-4.32),up,2,0.,.018)
    span=[];supports=[]
    for k in range(4):
        x,y=tray_origin(k);S=tray_sign(k)
        n=d_name(k,"True_crescent_cutout_pull")
        if ray(n,(x+S*184.5,y+.18,24.58),(-S,0.,0.),23.8) is not None:
            raise ValueError(n+" not a physical machined hand opening")
        hit(n,(x+S*186.5,y+43.27,25.61),(-S,0.,0.),0,x+S*PULL1,.018)
        hit(d_name(k,"Felt_sorting_liner"),(x+.23,y+.15,31.86),down,2,DRAWER_Z,.018)
        for ss in (-1,1):
            b=d_name(k,"Independent_sliding_tongue_"+str(int(ss==1)))
            R0=rail_name(k%2,ss,"Hard_lower_runner");R1=rail_name(k%2,ss,"Captured_top_rail")
            rail=rail_name(k%2,ss,"Fixed_vertical_separator")
            for d in np.linspace(0.,MAX_TRAVEL,67):
                L=max(-355.27,x-157.36+S*d);R=min(355.27,x+157.36+S*d)
                if R-L<43.8:raise ValueError("drawer lost overlap before documented removable position")
                X0=(L+R)/2.;Y0=y+ss*105.5
                a=hit(R0,(X0,Y0,13.04),down,2,SLIDE_MIN,.016,8.5)[2]
                h=hit(R1,(X0,Y0,17.31),up,2,SLIDE_MAX,.017,8.5)[2]
                v=hit(b,(X0-S*d,Y0,9.82),up,2,TONGUE0,.018,5.5)[2]
                t=hit(b,(X0-S*d,Y0,18.45),down,2,TONGUE1,.018,6.5)[2]
                W=hit(rail,(X0,y+ss*103.3,14.6),(0.,ss,0.),1,y+ss*TRACK_WALL,.019,10.)[1]
                u=hit(b,(X0-S*d,y+ss*109.,14.51),(0.,-ss,0.),1,y+ss*TONGUE_Y1,.015,8.)[1]
                span.append((v-a,h-t,ss*(W-u)));supports.append(R-L)
    G=[round(min(a[j] for a in span),5) for j in range(3)]
    if any(c<.29 for c in G):raise ValueError("real drawer travel requires positive wood slide clearance")
    return {"work_surface_mm":[691.34,480.42],"retaining_lip_mm":round(RIM-BED,4),
            "four_genuine_pulls_four_foot_pads":True,"each_sample_movement_mm":MAX_TRAVEL,
            "guide_skin_samples":len(span),"drawer_bottom_top_side_actual_clearance_mm":G,
            "drawer_tongue_min_retained_overlap_mm":round(min(supports),5),
            "soft_fabric_witness_raised_above_puzzle":True}
def verify(label):
    sc=bpy.context.scene
    D={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(D)!=EXPECTED or any(o.type not in ("MESH","EMPTY") for o in sc.objects) or any(n.startswith("Photo") for n in D):
        raise ValueError(f"asset-only {EXPECTED} independent physical parts expected, got {len(D)}")
    for k in range(4):
        if len([n for n in D if n.startswith("D"+str(k)+"_")])!=11:
            raise ValueError("all individually editable sorting shallow draw components required")
    R=[]
    for n,o in D.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-7)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, min_face={area}, UV={len(o.data.uv_layers)}")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"actual_mechanical_geometry":inspect_geometry(lambda n,p,d,L:cast(D[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H080 Fieldfold")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("exactly eight packed product PBR maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("GLB v2 header required")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("GLB dual file independent product geometry and embedded maps required")
    print("H080 QA "+json.dumps(R),flush=True)

# Photography only: actual fitting irregular paperboard pieces cut from original scenic artwork.
NX=16;NY=10;DX=33.9;DY=34.85;PZ=2.36
CUT=((0.,0.),(.24,0.),(.343,0.),(.405,.023),(.452,.073),(.403,.124),(.396,.174),(.438,.211),
     (.50,.222),(.562,.211),(.604,.174),(.597,.124),(.548,.073),(.595,.023),(.657,0.),(.76,0.),(1.,0.))
def tab(i,j,k):
    return -1 if (i*597+j*439+k*393+i*j*113)%11<5 else 1
def trace(p,q,d):
    x,y=p;u,v=q;X=u-x;Y=v-y
    if d==0:return ((x,y),(u,v))
    return tuple((x+X*t-Y*z*d,y+Y*t+X*z*d) for t,z in CUT)
def outer(i,j):
    x=(i-NX*.5)*DX;y=(j-NY*.5)*DY
    P=((x,y),(x+DX,y),(x+DX,y+DY),(x,y+DY))
    H=((0 if j==0 else tab(i,j,0)),(0 if i==NX-1 else tab(i+1,j,1)),
       (0 if j==NY-1 else -tab(i,j+1,0)),(0 if i==0 else -tab(i,j,1)))
    return tuple(z for k in range(4) for z in trace(P[k],P[(k+1)%4],H[k])[:-1])
def inset(p,d):
    def inward(a,b):
        x=b[0]-a[0];y=b[1]-a[1];L=math.hypot(x,y)
        return(-y/L,x/L)
    Q=[]
    for k,b in enumerate(p):
        a=inward(p[k-1],b);c=inward(b,p[(k+1)%len(p)])
        f=d/(1.+a[0]*c[0]+a[1]*c[1])
        Q.append((b[0]+(a[0]+c[0])*f,b[1]+(a[1]+c[1])*f))
    return Q
def art_image(N,M):
    x,y=np.meshgrid(np.linspace(0.,1.,N),np.linspace(1.,0.,M));a=np.random.default_rng(80103329)
    t=np.clip((y-.43)/.57,0.,1.)
    sky=(np.asarray((.928,.656,.393))[None,None,:]*(1-t[:,:,None])+np.asarray((.299,.418,.481))[None,None,:]*t[:,:,None])
    sun=np.hypot((x-.713)*1.44,y-.728)
    sky*=1.+.13*np.exp(-sun[:,:,None]**2/.016)
    sky=np.where((sun<.061)[:,:,None],np.asarray((.983,.811,.498)),sky)
    for i in range(7):
        f=.626-i*.044+(.059 if i%3==0 else .035)*np.sin(2*np.pi*((1.35+.14*i)*x+.13+.212*i))
        f+=.026*np.cos(2*np.pi*(3.1*x+i*.15))+.017*np.sin(2*np.pi*(7.31*x+i*.16))
        col=np.array(((.464,.472,.478),(.483,.440,.451),(.632,.412,.322),(.617,.389,.252),
                      (.563,.386,.232),(.412,.378,.250),(.291,.337,.247))[i])
        sky=np.where((y<f)[:,:,None],col[None,None,:]*(.945+.116*y[:,:,None]),sky)
    cx=.51+.076*np.sin(y*17.9+.36)+.018*np.sin(33.4*y)
    wi=(.139*np.maximum(0.,1.-y/.435)**.8)
    vv=(abs(x-cx)<wi)&(y<.435)
    river=np.asarray((.375,.517,.494))[None,None,:]*(.795+.245*np.sin(17.*y+2.*x)[:,:,None])
    ref=(abs(x-cx)<.45*wi)&vv&(np.sin(y*609+x*49)>.63)&(y<.32)
    river=np.where(ref[:,:,None],np.asarray((.86,.696,.482))[None,None,:],river)
    sky=np.where(vv[:,:,None],river,sky)
    for i in range(64):
        X=a.uniform(.001,.999);Y=a.uniform(.056,.329);H=a.uniform(.018,.081)
        if abs(X-(.51+.076*np.sin(Y*17.9+.36)+.018*np.sin(33.4*Y)))<.17:continue
        W=H*(.10+.08*a.random())
        c=np.array((.192,.236,.197))*(.85+.47*a.random())
        C=((y-Y)<H)&(y>Y)&(abs(x-X)<W*np.power(np.maximum(0.,1.-(y-Y)/H),.73))
        sky=np.where(C[:,:,None],c,sky)
    speck=a.normal(0.,.010,(M,N))+.022*lattice(a,41,N)[:M,:]
    return np.clip(sky+speck[:,:,None],0.,1.).astype(np.float32)
def art_material(out):
    m,b=mat("Photo only • original printed sunrise over Fieldfold valley",.64,(.614,.459,.29))
    with tempfile.TemporaryDirectory(dir=out) as t:
        f=Path(t)/"H080_photo_only_valley.png";png(f,art_image(1440,930))
        im=bpy.data.images.load(str(f),check_existing=False);im.pack()
    nd=m.node_tree.nodes.new("ShaderNodeTexImage");nd.image=im;m.node_tree.links.new(nd.outputs["Color"],b.inputs["Base Color"])
    return m
def tile(c,i,j,P,text,paper):
    Q=inset(outer(i,j),.232)
    V,F,uv=blank(Q,flat(0.),flat(PZ))
    uv=[tuple((.5+V[k][0]/(NX*DX),.5+V[k][1]/(NY*DY)) for k in q) for q in F]
    o=geom(c,f"Photo only puzzle piece {i:02d}-{j:02d}",V,F,uv,text);o.data.materials.append(paper)
    for q,p in zip(F,o.data.polygons):
        p.material_index=0 if all(V[k][2]>2.1 for k in q) else 1
    xi=(i+.5-NX*.5)*DX;yi=(j+.5-NY*.5)*DY
    A,x,y,z=P
    if A:
        v=np.asarray(((math.cos(A),-math.sin(A)),(math.sin(A),math.cos(A))))@np.asarray((xi,yi))
        put(o,x-v[0],y-v[1],z);o.rotation_euler.z=A
    else:put(o,x-xi,y-yi,z)
    return o
def assemblies():
    gaps={(12,6),(13,6),(13,7),(14,7),(12,8),(13,8),(14,8),(9,6),(9,5),(10,5),(4,2),
          (4,3),(3,3),(3,4),(6,4),(7,4),(7,3),(1,7),(2,7),(2,8),(3,8),(5,8),(6,8),(9,8)}
    return tuple((i,j) for j in range(NY) for i in range(NX) if (i,j) not in gaps),tuple(sorted(gaps))
PULL_POS={
 "hero":(182.,92.,87.,175.),"working":(45.,96.,156.,121.),"sort":(0.,0.,254.,210.),
 "track":(0.,0.,286.,0.),"covered":(0.,0.,0.,0.),"cover":(0.,0.,0.,38.),
 "underside":(88.,83.,98.,96.),"empty":(123.,0.,0.,126.)}
def photo(c,out,view):
    M=art_material(out);B=mat("Photo only warm recycled cut paperboard",.77,(.56,.407,.248))[0]
    made,loose=assemblies()
    ox,oy=-12.,18.57
    for i,j in made:
        x=(i+.5-NX*.5)*DX;y=(j+.5-NY*.5)*DY
        tile(c,i,j,(0.,ox+x,oy+y,BED+.015),M,B)
    for K,(i,j) in enumerate(loose):
        D0=K%4;n=K//4
        d=PULL_POS[view][D0]
        if d<45.:continue
        a,b=tray_origin(D0);ss=tray_sign(D0)
        X0=a+ss*(d+128.-61.5*(n%2));Y0=b-62.2+63.3*(n//2)
        tile(c,i,j,((-1)**K*(.11+.07*n),X0,Y0,DRAWER_Z+.016),M,B)
def pose(sc,view):
    under=view=="underside";covered=view in ("covered","cover")
    for o in sc.objects:
        n=o.name
        if n.startswith("Cover_"):o.hide_render=not covered
        if len(n)>3 and n[0]=="D" and n[1] in "0123" and n[2]=="_":
            k=int(n[1]);x,y=tray_origin(k);put(o,x+tray_sign(k)*PULL_POS[view][k],y)
        if view=="track" and n in (LP[0],LP[1],*BRIM):
            o.hide_render=True # lift the editable deck off-camera to show captive channels
    if under:
        from mathutils import Matrix
        bpy.context.view_layer.update()
        M=Matrix.Translation(Vector((0.,0.,RIM/1000.)))@Matrix.Rotation(math.pi,4,"X")
        for o in sc.objects:o.matrix_world=M@o.matrix_world



CAM={
 "hero":((.462,-.998,.981),(0.,-.009,.024),1.299,.78),
 "working":((0.,-.095,1.381),(.03,.021,.026),1.185,.78),
 "sort":((.729,-.473,.468),(.379,-.066,.028),.679,.85),
 "track":((.637,-.269,.208),(.356,-.117,.025),.452,.78),
 "covered":((.435,-.762,.773),(0.,-.006,.025),.980,.85),
 "cover":((.511,-.437,.261),(.315,-.186,.05),.315,.84),
 "underside":((.288,-.779,.661),(0.,.005,.022),1.164,.79),
 "empty":((.351,-.837,.669),(.0,-.008,.024),1.183,.80)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • Fieldfold on an uncluttered home table",sc.collection)
    if a.view in ("hero","working","sort"):photo(c,a.out,a.view)
    floor=mat("Photo only quiet tobacco-gray matte table",.831,(.121,.106,.092))[0]
    block(c,"Photo only unbroken tabletop",-2139.,2139.,-2096.,2102.,-42.,-.26,8.2,floor)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,ratio=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.16 if a.view in ("sort","track") else -1.24
    sc.world=bpy.data.worlds.new("Photo only • soft home ambience");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.528,.513,.473,1.);q.inputs["Strength"].default_value=.34
    for n,q,w,ws,hs,col,look in (
        ("Broad low warm side window reads woven mat",(-.486,-.552,.763),101.7,.548,.478,(1.,.885,.746),(0.,.002,.026)),
        ("Soft gentle slate edge against birch layers",(.604,-.239,.368),40.4,.249,.359,(.825,.909,1.),(.182,-.061,.030)),
        ("Narrow late afternoon highlight on wood seams",(-.216,.45,.563),45.8,.339,.217,(1.,.921,.798),(0.,.054,.028)),
        ("Low side fill in real drawer throats",(.426,.197,.161),8.7,.205,.177,(.933,.91,.819),(.267,.074,.016))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
