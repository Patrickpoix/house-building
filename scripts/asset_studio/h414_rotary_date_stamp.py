"""H414 / Alda: hand-held four-wheel office date stamp.
Scale/function reference: Trodat Classic 1010, four adjustable 4 mm bands.
https://www.trodat.net/int/en/products/b2c/c1/at-work/c2/trodat-classic/c3/date-stamp-1/p/1010
Original walnut mushroom grip, fern steel yoke, bronze wheels and dot-matrix
date relief. BLEND/GLB retain both indexed settings and separately editable parts.
Geometric print-footprint evidence only; no force, ink transfer or durability simulation.
CLI: -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|alternate [width] [samples]
"""
import sys,math,re,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ID="H414"
HANDLE="01 Turned walnut mushroom handle"
COLLAR="02 Brass threaded grip ferrule"
BRIDGE="03 Cased yoke top bridge"
LEFT="04 Left axle cheek"
RIGHT="05 Right axle cheek"
UPPER="06 Upper continuous shaft"
LOWER="07 Lower impression shaft"
WOOD="Warm smoked walnut"
BRASS="Satin champagne bronze"
STEEL="Mist fern powder steel"
NICKEL="Neutral satin spindle steel"
RUBBER="Dark plum impression rubber"
DOT="Slightly inked relief dots"
KEY="Advance one indexed date field"
W=(3.36,3.36,10.22,12.48)
GAP=1.64
X0=-(sum(W)+3*GAP)/2
XS=np.cumsum(np.r_[X0,W[:-1]+np.repeat(GAP,3)])+np.array(W)*.5
ZAX=(22.47,6.32)
AXR=(1.17,1.22)
HALF=6.83
BOTTOM=.46
H=27.3
R=3.20
A=HALF-R
V=H-2*R
Q=math.pi/2*R
PERI=4*A+2*V+4*Q
PITCH=PERI/12
DX,DY=.54,.572
FIELDS=(tuple("123012301230"),tuple("4567890123  "),("MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC","JAN","FEB"),
        tuple(str(y) for y in range(2026,2038)))
PIX={
"0":("01110","11011","11011","11011","11011","11011","01110"),
"1":("00100","01100","00100","00100","00100","00100","01110"),
"2":("01110","10001","00001","00010","00100","01000","11111"),
"3":("11110","00001","00001","01110","00001","00001","11110"),
"4":("00010","00110","01010","10010","11111","00010","00010"),
"5":("11111","10000","10000","11110","00001","10001","01110"),
"6":("01110","10000","10000","11110","10001","10001","01110"),
"7":("11111","00001","00010","00100","01000","01000","01000"),
"8":("01110","10001","10001","01110","10001","10001","01110"),
"9":("01110","10001","10001","01111","00001","00001","01110"),
"A":("01110","10001","10001","11111","10001","10001","10001"),
"B":("11110","10001","10001","11110","10001","10001","11110"),
"C":("01111","10000","10000","10000","10000","10000","01111"),
"D":("11110","10001","10001","10001","10001","10001","11110"),
"E":("11111","10000","10000","11110","10000","10000","11111"),
"F":("11111","10000","10000","11110","10000","10000","10000"),
"G":("01111","10000","10000","10111","10001","10001","01111"),
"J":("00111","00010","00010","00010","10010","10010","01100"),
"L":("10000","10000","10000","10000","10000","10000","11111"),
"M":("10001","11011","10101","10101","10001","10001","10001"),
"N":("10001","11001","10101","10011","10001","10001","10001"),
"O":("01110","10001","10001","10001","10001","10001","01110"),
"P":("11110","10001","10001","11110","10000","10000","10000"),
"R":("11110","10001","10001","11110","10100","10010","10001"),
"S":("01111","10000","10000","01110","00001","00001","11110"),
"T":("11111","00100","00100","00100","00100","00100","00100"),
"U":("10001","10001","10001","10001","10001","10001","01110"),
"V":("10001","10001","10001","10001","10001","01010","00100"),
"Y":("10001","10001","01010","00100","00100","00100","00100"),
" ":("00000",)*7}

def names(i):
    label=("day tens","day units","month","year")[i]
    return tuple(f"{10+3*i+j:02d} {k} {label}" for j,k in enumerate(("Index wheel","Endless rubber band","Embossed date relief")))

def expected():
    E={HANDLE:WOOD,COLLAR:BRASS,BRIDGE:STEEL,LEFT:STEEL,RIGHT:STEEL,UPPER:NICKEL,LOWER:NICKEL}
    for i in range(4):E.update(dict(zip(names(i),(BRASS,RUBBER,DOT))))
    return E

def flat(name,c,r,m=0.):
    a=bpy.data.materials.new(name);a.diffuse_color=(*c,1);a.use_nodes=True
    N=a.node_tree.nodes["Principled BSDF"].inputs
    N["Base Color"].default_value=(*c,1);N["Roughness"].default_value=r;N["Metallic"].default_value=m
    return a

def grain(out):
    rng=np.random.default_rng(414381)
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    low=lattice(rng,17);med=lattice(rng,172);fine=lattice(rng,431)
    drift=.020*np.sin(math.tau*(u*.91+.12))+.007*np.cos(2*math.pi*(3*u+.6*v))
    g=np.sin(math.tau*(20*(v+drift)+.24*low))
    pore=np.exp(-7*np.abs(np.sin(math.tau*(46*(v+drift)+.33*low))))*(.36+.64*med)
    tint=1+.103*g+.071*low-.058*pore+.025*med
    C=tint[...,None]*np.array((.464,.298,.187),np.float32)
    return material(out,WOOD,C,.515+.023*g+.025*pore+.013*med,.007*g+.0024*fine-.007*pore,94.)

def path(ss,off=0.):
    p=np.mod(np.asarray(ss,dtype=float),PERI)
    Y=np.empty_like(p);Z=np.empty_like(p);NY=np.empty_like(p);NZ=np.empty_like(p)
    offset=0.
    seg=((A,"b"),(Q,"br"),(V,"r"),(Q,"tr"),(2*A,"t"),(Q,"tl"),(V,"l"),(Q,"bl"),(A,"b2"))
    geometry={"br":(A,BOTTOM+R,-math.pi/2),"tr":(A,BOTTOM+H-R,0.),
              "tl":(-A,BOTTOM+H-R,math.pi/2),"bl":(-A,BOTTOM+R,math.pi)}
    for i,(length,k) in enumerate(seg):
        ids=(p>=offset)&((p<offset+length) if i+1<len(seg) else (p<=PERI))
        a=p[ids]-offset
        if k in geometry:
            y,z,f=geometry[k];q=f+a/R
            ny=np.cos(q);nz=np.sin(q);cy=y+R*ny;cz=z+R*nz
        elif k in ("b","b2"):
            cy=a if k=="b" else a-A;cz=BOTTOM;ny=0.;nz=-1.
        elif k=="r":
            cy=HALF;cz=BOTTOM+R+a;ny=1.;nz=0.
        elif k=="t":
            cy=A-a;cz=BOTTOM+H;ny=0.;nz=1.
        else:
            cy=-HALF;cz=BOTTOM+H-R-a;ny=-1.;nz=0.
        Y[ids]=cy+off*ny;Z[ids]=cz+off*nz;NY[ids]=ny;NZ[ids]=nz
        offset+=length
    return Y,Z

def chars(label,x):
    for i,c in enumerate(label):
        for r,line in enumerate(PIX[c]):
            for j,on in enumerate(line):
                yield (x+DX*(j-2+6*(i-(len(label)-1)/2)),DY*(3-r),on=="1")

def bandrows(i):
    x=XS[i];w=W[i]
    s=np.arange(384)*PERI/384.
    RRR=[]
    for f,off in ((-w/2+.12,0.),(w/2-.12,0.),(w/2,-.105),(w/2,-.477),
                  (w/2-.12,-.586),(-w/2+.12,-.586),(-w/2,-.477),(-w/2,-.105)):
        y,z=path(s,off);RRR.append(np.c_[np.full(len(s),x+f),y,z])
    return np.asarray(RRR)

def dots_for(i,advance,flatten=False):
    phi=np.arange(12)*math.tau/12
    C=np.cos(phi);S=np.sin(phi)
    for k,label in enumerate(FIELDS[i]):
        if flatten and k!=advance:continue
        for x,y,active in chars(label,XS[i]):
            if not active:continue
            rows=[]
            for rho,t in ((.209,-.07),(.237,.06),(.218,.411),(.166,.46)):
                if flatten:
                    Y=y+rho*S;Z=np.full(len(S),(.032+.055*t))
                else:Y,Z=path((k-advance)*PITCH+y+rho*S,t)
                rows.append(np.c_[x+rho*C,Y,Z])
            yield np.asarray(rows)

def x_spindle(profile,cz):
    a=np.arange(112)*math.tau/112
    return np.asarray([np.c_[np.full(len(a),x),r*np.cos(a),cz+r*np.sin(a)] for r,x in profile])

def wheel(i,pose):
    x=XS[i]+W[i]/2+.77
    a=np.arange(180)*math.tau/180-pose*math.tau/12
    corr=.5+.5*np.cos(27*a+pose*math.tau*27/12)
    P=[]
    for r,h,k in ((8.55,-.51,.08),(9.01,-.42,.18),(9.21,-.29,.32),(9.21,.29,.32),
                  (9.01,.42,.18),(8.55,.51,.08),(1.54,.51,0.),(1.38,.37,0.),
                  (1.38,-.37,0.),(1.54,-.51,0.)):
        rad=r-k*corr
        P.append(np.c_[np.full(len(a),x+h),rad*np.cos(a),ZAX[0]+rad*np.sin(a)])
    return np.asarray(P)

def support_rows(side):
    n=36;theta=np.linspace(0,math.tau,n,endpoint=False)
    y=8.1*np.cos(theta);z=16.96+14.15*np.sin(theta)
    # Slightly squared organic cheek: material around both axles, no broad box side.
    y=np.sign(y)*np.abs(y/8.1)**.67*8.1
    z=16.96+np.sign(z-16.96)*np.abs((z-16.96)/14.15)**.71*14.15
    P=[]
    for a,s in ((-.82,.95),(-.72,.989),(-.52,1.),(.52,1.),(.72,.989),(.82,.95)):
        P.append(np.c_[np.full(n,side*19.75+a),y*s,16.96+(z-16.96)*s])
    return np.asarray(P)

def rounded(w,d,r,n=15):
    P=[]
    for k,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(k*math.pi/2,(k+1)*math.pi/2,n)
        P.extend(np.c_[x*(w/2-r)+r*np.cos(a),y*(d/2-r)+r*np.sin(a)])
    return np.asarray(P)

def bridge_rows():
    coords=[]
    for w,d,r,z in ((36.7,13.7,3.1,30.35),(39.4,15.3,3.8,30.53),(41.5,16.7,4.15,31.24),
                    (41.7,16.95,4.25,32.35),(41.15,16.65,4.09,33.09),(39.2,15.5,3.65,33.60)):
        a=rounded(w,d,r);coords.append(np.c_[a,np.full(len(a),z)])
    return np.asarray(coords)

def handle(profile):
    a=np.arange(104)*math.tau/104;C=np.cos(a);S=np.sin(a)
    A=[]
    for rx,ry,z in profile:
        A.append(np.c_[rx*C,ry*S,np.full(len(a),z)])
    return np.asarray(A)

def loft_data(R,ring=False):
    J,n=R.shape[:2];F=[];UV=[]
    WU=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(axis=1))]
    WU/=WU[-1]
    if ring:WU=np.arange(J+1)/J
    planar=lambda v:(.5+v[0]/48.,.5+v[1]/48.)
    if not ring:
        F.append(tuple(reversed(range(n))));UV.extend(planar(R[0,j]) for j in F[-1])
    for i in range(J if ring else J-1):
        k=(i+1)%J
        for j in range(n):
            l=(j+1)%n;F.append((i*n+j,i*n+l,k*n+l,k*n+j))
            UV.extend(((WU[i],j/n),(WU[i],(j+1)/n),(WU[i+1],(j+1)/n),(WU[i+1],j/n)))
    if not ring:
        F.append(tuple((J-1)*n+j for j in range(n)));UV.extend(planar(R[-1,j]) for j in range(n))
    return R.reshape(-1,3),F,UV

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def shape(o,P):
    o.shape_key_add(name="Basis")
    k=o.shape_key_add(name=KEY)
    k.data.foreach_set("co",(np.asarray(P)*.001).astype(np.float32).reshape(-1));k.value=0.

def compound(name,rows,mat=None,ring=False,other=None,smooth=True):
    P=[];F=[];UV=[]
    for R in rows:
        pp,ff,uu=loft_data(R,ring)
        F.extend(tuple(len(P)+j for j in f) for f in ff);P.extend(pp.tolist());UV.extend(uu)
    m=bpy.data.meshes.new(name);m.from_pydata((np.array(P)*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source part "+name)
    if mat:
        m.materials.append(mat)
        m.uv_layers.new(name="Alda measured surface UV").data.foreach_set("uv",np.asarray(UV,np.float32).reshape(-1))
        for f in m.polygons:f.material_index=0;f.use_smooth=smooth and len(f.vertices)==4
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    if other is not None:shape(o,np.concatenate([q.reshape(-1,3) for q in other],axis=0))
    return o

def axle_bore(o,x,z,r,mat):
    Q=x_spindle(((r,x-2.5),(r,x+2.5)),z)
    c=compound("Temporary removed axle bore",[Q]);bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new("Through shaft seat","BOOLEAN");m.object=c;m.solver="EXACT"
    bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(c,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for f in o.data.polygons:f.material_index=0
    recalc(o.data)

def build_parts(out):
    Wo=grain(out);N=flat(NICKEL,(.429,.418,.370),.37,.78)
    G=flat(BRASS,(.450,.354,.224),.35,.74)
    C=flat(STEEL,(.228,.279,.223),.49,.39)
    Ru=flat(RUBBER,(.108,.079,.094),.71)
    To=flat(DOT,(.137,.097,.104),.65)
    compound(HANDLE,[handle(((5.68,5.45,37.43),(6.63,6.12,38.21),(7.2,6.67,40.48),
       (7.44,6.81,44.22),(8.47,7.61,49.48),(11.38,9.92,54.02),(14.10,11.92,58.06),
       (16.47,13.75,61.54),(17.65,14.76,64.23),(17.65,14.8,66.27),(16.63,13.91,68.14),
       (14.40,12.31,69.53),(10.52,9.2,70.84),(5.25,4.82,71.50),(1.6,1.5,71.57)))],Wo)
    compound(COLLAR,[handle(((6.72,6.52,32.86),(7.48,7.24,33.38),(7.58,7.31,33.83),
      (6.86,6.75,34.24),(6.33,6.14,35.21),(6.33,6.14,38.83),(6.14,5.97,39.11)))],G)
    compound(BRIDGE,[bridge_rows()],C)
    for name,s in ((LEFT,-1),(RIGHT,1)):
        o=compound(name,[support_rows(s)],C)
        for z,r in zip(ZAX,AXR):axle_bore(o,s*19.75,z,r+.147,C)
    for name,z,r in zip((UPPER,LOWER),ZAX,AXR):
        rr=((.87,-21.20),(1.65,-21.08),(1.77,-20.88),(1.69,-20.74),(r,-20.65),
            (r,20.65),(1.69,20.74),(1.77,20.88),(1.65,21.08),(.87,21.20))
        compound(name,[x_spindle(rr,z)],N)
    for i in range(4):
        wn,bn,dn=names(i)
        compound(wn,[wheel(i,0)],G,ring=True,other=[wheel(i,1)])
        compound(bn,[bandrows(i)],Ru,ring=True)
        compound(dn,dots_for(i,0),To,other=dots_for(i,1))

def destination(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Run from main house-building using rNN")
    return Path.cwd()/ "assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";build_parts(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def inspect(o,mode,want):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=want or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Reopened part lacks UV or PBR "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=e.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    tiny=sum(p.calc_area()<1.e-14 for p in b.faces);vol=b.calc_volume(signed=True)
    if bad or tiny or vol<=0.:raise ValueError("Invalid reopened mesh "+str((o.name,bad,tiny,vol)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.
    T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,limit):
    v,_,_,r=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),limit*.001)
    return None if v is None else float(r)*1000.

def verify(out,mode):
    sc=load(out,ID,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(O)!=set(E):raise ValueError("Unexpected reopened parts "+str(set(O)^set(E)))
    G={n:inspect(o,mode,E[n]) for n,o in O.items()}
    if not 71.42<float(G[HANDLE][0][:,2].max())<71.72:raise ValueError("Unexpected handle height")
    if not G[HANDLE][1].overlap(G[COLLAR][1]) or not G[COLLAR][1].overlap(G[BRIDGE][1]):
        raise ValueError("Unseated handle and collar")
    for n in (LEFT,RIGHT):
        if not G[n][1].overlap(G[BRIDGE][1]):raise ValueError("A yoke shoulder missed its bridge")
        for s in (UPPER,LOWER):
            if G[n][1].overlap(G[s][1]):raise ValueError("A yoke cheek interferes with its true axle")
    K=[]
    for i in range(4):
        a,b,c=names(i)
        if not G[b][1].overlap(G[c][1]):raise ValueError("Relief isn't bonded to its real belt")
        if G[a][1].overlap(G[UPPER][1]):raise ValueError("Thumbwheel shaft interference")
        k=[]
        for n in (a,c):
            sh=O[n].data.shape_keys
            if sh is None or sh.key_blocks.get(KEY) is None or abs(sh.key_blocks[KEY].value)>1e-6:
                raise ValueError("An indexed choice was lost "+n)
            k.append(sh.key_blocks[KEY])
        K.append(k)
    bandgap=[G[names(i+1)[1]][0][:,0].min()-G[names(i)[1]][0][:,0].max() for i in range(3)]
    if not all(1.61<r<1.67 for r in bandgap):raise ValueError("Rubber bands clash laterally")
    history=[]
    for choices in ((0,0,0,0),(1,0,0,0),(1,1,1,1)):
        for i,choice in enumerate(choices):
            for k in K[i]:k.value=float(choice)
        bpy.context.view_layer.update()
        pixels=0;printed=0;symbols=[];planes=[]
        for i,choice in enumerate(choices):
            a,b,c=names(i)
            wheelP,wheelT=inspect(O[a],mode,BRASS)
            DotP,DotT=inspect(O[c],mode,DOT)
            if not G[b][1].overlap(DotT):raise ValueError("Indexed relief separated from belt")
            x=XS[i]+W[i]/2+.77
            for phi in np.linspace(.013,math.tau+.013,18,endpoint=False):
                d=(0.,math.cos(phi),math.sin(phi))
                bore=ray(wheelT,(x,0.,ZAX[0]),d,3.)
                pin=ray(G[UPPER][1],(x,0.,ZAX[0]),d,3.)
                if bore is None or pin is None or not .17<bore-pin<.25:
                    raise ValueError("True thumbwheel axle fit wrong "+str((i,choice,bore,pin)))
            text=FIELDS[i][choice];symbols.append(text)
            for X,Y,bit in chars(text,XS[i]):
                hit=ray(DotT,(X,Y,-.14),(0,0,1),.34)
                if bit:
                    if hit is None or abs(hit-.14)>.021:raise ValueError("Expected geometry did not print "+str((i,text,X,Y,hit)))
                    printed+=1;planes.append(hit-.14)
                elif hit is not None:raise ValueError("Raised geometry marks an expected blank pixel")
                pixels+=1
        history.append(dict(indices=choices,footprint=" ".join(symbols),pixel_probes=pixels,raised_pixels=printed,
                            impression_plane_min_max_mm=[min(planes),max(planes)]))
    report=dict(status="passed",format=mode,parts=len(O),band_count=4,band_cells=12,dot_gain_not_simulated=True,
       actual_history=history,print_height_mm=6*DY+2*.166,band_side_gaps_mm=bandgap)
    with (out/("h414-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def print_prop():
    paper=flat("Photo only ivory correspondence",(.780,.733,.627),.84)
    ink=flat("Photo only brown red letterpress ink",(.292,.109,.106),.68)
    p=rounded(51.,36.,2.1)
    p[:,0]+=15.;p[:,1]-=6.
    Q=np.asarray([np.c_[p,np.full(len(p),z)] for z in (.016,.207)])
    compound("Photo only clipped paper note",[Q],paper)
    for i in range(4):
        A=list(dots_for(i,0,True))
        for q in A:q[:,:,0]+=19.1;q[:,:,1]-=8.9;q[:,:,2]+=.204
        compound("Photo only matching printed date part "+str(i),A,ink)

def render(out,mode,view,w="1920",spp="64"):
    presets={"hero":((-.100,-.116,.123),(0.,0.,.037),.111),
       "detail":((-.112,-.167,.111),(0.,-.006,.017),.065),
       "alternate":((-.112,-.157,.104),(0.,-.003,.017),.067),
       "use":((-.107,-.153,.153),(.009,-.006,.037),.133)}
    p,t,s=presets[view];dest=out/(mode+"-"+view+"-"+w+".png")
    if dest.exists():raise FileExistsError(dest)
    sc=load(out,ID,mode);obs=[o for o in sc.objects if o.type=="MESH"]
    if view in ("detail","alternate"):
        # Tilt toward the camera so the visible texture is actual underside relief geometry.
        z=Matrix.Rotation(math.radians(-56),4,"X")
        lift=-min((z@o.matrix_world@v.co).z for o in obs for v in o.data.vertices)+.00015
        q=Matrix.Translation((0.,.009,lift))@z
        for o in obs:o.matrix_world=q@o.matrix_world
        if view=="alternate":
            for o in obs:
                if o.data.shape_keys:
                    k=o.data.shape_keys.key_blocks.get(KEY)
                    if k:k.value=1.
    if view=="use":
        for o in obs:o.location.x=-.021
        print_prop()
    cam=studio(sc);cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.001
    gray=bpy.data.materials.get("Temporary - matte gray")
    if gray:gray.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.316,.295,.263,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=destination(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|alternate [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
