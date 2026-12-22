"""H418 / Bracken: A4 thermal pouch laminator and front support tray.
Reference for two-roller A4 class and manual pouch release only:
https://www.gbceurope.com/en-gb/products/laminating-machines--supplies/laminating-machines/gbc-inspire-a4-laminator/
Original burnt-clay and warm charcoal housing; genuine entry and exit slot,
floating upper rollers, real protective case and separate power socket.
Geometric visual asset only; no heat, electrical or lamination performance claims.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|released [px] [spp]
"""
import math,re,sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H418"
BOTTOM="01 Warm graphite bottom enclosure"
TOP="02 Baked clay upper cowling with through path"
TRAY="03 Long fold-free exit support"
UR="04 Upper floating silicone roller sleeve"
LR="05 Lower anchored silicone roller sleeve"
US="06 Upper separate supporting shaft"
LS="07 Lower separate supporting shaft"
FRAME=("08 Left formed roller carrier","09 Right formed roller carrier")
BLOCK=("10 Upper roaming left bearing","11 Upper roaming right bearing",
       "12 Lower fixed left bearing","13 Lower fixed right bearing")
GUIDE=("14 Rear lower pouch guide","15 Front lower pouch guide","16 Rear upper pouch guide","17 Front upper pouch guide")
SLIDER="18 Moss release tab"
SOCKET="19 Molded rear power socket"
PINS=("20 Rear socket contact left","21 Rear socket contact right")
STATUS="22 Inlaid operating indicator panel"
LEDS=("23 Amber molded lightpipe","24 Moss ready lightpipe")
FEET=("25 Left front seating pad","26 Right front seating pad","27 Left rear seating pad","28 Right rear seating pad")
SWITCH="29 Right-rear quiet rocker"
LIFT="Release upper rollers 1.75 mm"
BASEMAT="Baked charcoal polymer"
TOPMAT="Warm clay porcelain polymer"
TRAYMAT="Smoked amber support insert"
ROLMAT="Soft gray silicone sleeves"
NICKEL="Satin nickel shafts"
CARRIER="Warm olive internal bearing case"
SWMAT="Warm olive molded rocker"
INSET="Dark graphite service panel"
IO="Warm brown backup power shell"
LIGHTA="Amber indicator polymer"
LIGHTB="Moss green indicator polymer"
FEETMAT="Grounded graphite anti-slip"
Z=24.55
R=8.11
GAP=.358
Y=0.
ZL=Z-R-GAP/2
ZU=Z+R+GAP/2
PITCH=1.75
WIDTH=241.50
SUPPORT_RO=6.58
SUPPORT_RI=4.32
STEEL_R=4.16
CONN_X=-127.3
CONN_Z=12.7

def expected():
    A={BOTTOM:BASEMAT,TOP:TOPMAT,TRAY:TRAYMAT,UR:ROLMAT,LR:ROLMAT,US:NICKEL,
       LS:NICKEL,SLIDER:SWMAT,SOCKET:IO,STATUS:INSET,LEDS[0]:LIGHTA,LEDS[1]:LIGHTB,SWITCH:SWMAT}
    A.update({x:CARRIER for x in (*FRAME,*BLOCK,*GUIDE)})
    A.update({x:NICKEL for x in PINS});A.update({x:FEETMAT for x in FEET})
    return A

def plain(n,c,r,mt=0.):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1);a.use_nodes=True
    b=a.node_tree.nodes["Principled BSDF"].inputs
    b["Base Color"].default_value=(*c,1);b["Roughness"].default_value=r;b["Metallic"].default_value=mt
    return a

def enamel(out):
    rng=np.random.default_rng(418472)
    m=lattice(rng,47);n=lattice(rng,257);f=lattice(rng,648)
    C=(1+.047*m+.027*n+.011*f)[...,None]*np.array((.631,.386,.252),np.float32)
    return material(out,TOPMAT,C,.492+.033*m+.022*n,.0082*n+.0021*f,331.)

def rr(w,d,r,n=16):
    p=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        q=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        p.extend(np.c_[u*(w/2-r)+r*np.cos(q),v*(d/2-r)+r*np.sin(q)])
    return np.asarray(p)

def loft(H,loc=(0.,0.)):
    m=[]
    for w,d,r,z in H:
        q=rr(w,d,r)+np.array(loc)
        m.append(np.c_[q,np.full(len(q),z)])
    return np.asarray(m)

def plate(w,d,r,xy,z,h,b):
    return loft([(w-2*a,d-2*a,r-a,z+c) for a,c in ((b,0),(.39*b,.16*b),(0,b),(0,h-b),(.39*b,h-.16*b),(b,h))],xy)

def along_y(a):
    return np.asarray(a)[...,[0,2,1]]

def lower_body():
    return loft(((314.7,105.0,25.10,1.46),(324.26,111.7,26.45,1.91),
      (330.96,115.84,28.21,2.94),(334.13,118.62,29.24,4.61),(335.11,119.62,29.70,8.26),
      (335.28,119.77,29.76,17.8),(334.45,119.12,29.44,22.33),(333.24,117.83,28.95,23.94),
      (330.38,115.24,27.83,24.15),(326.43,112.34,27.37,23.67),
      (324.35,110.60,26.44,22.12),(321.84,108.18,25.24,11.70),
      (320.15,106.32,24.37,7.93),(316.17,102.89,23.14,6.72),(311.91,98.74,21.27,6.48)))

def upper_body():
    return loft(((307.59,92.32,19.94,44.18),(312.06,95.7,21.09,44.03),
       (318.0,100.77,23.04,42.6),(321.2,105.09,24.96,39.92),(324.85,108.74,26.14,34.94),
       (327.16,110.92,27.27,27.43),(328.22,112.55,28.02,24.09),
       (331.24,115.47,28.84,23.93),(334.19,118.36,29.10,24.40),(336.4,120.14,30.18,26.17),
       (336.64,120.36,30.36,31.82),(336.3,119.92,30.30,36.51),(335.2,118.66,29.85,41.18),
       (332.34,116.35,28.83,44.51),(328.76,112.61,27.19,47.25),
       (324.10,108.11,25.78,49.25),(318.46,102.09,24.54,50.15)))

def pathway():
    return plate(WIDTH,135.1,2.145,(0.,0.),22.17,5.49,.28)

def xspin(Z,R,C,n=112):
    theta=np.arange(n)*math.tau/n
    return np.asarray([np.c_[np.full(n,x),Y+r*np.cos(theta),Z+r*np.sin(theta)] for x,r in C])

def annular(z,x0,x1,outer,inner):
    rr0=((x0,outer-.31),(x0+.13,outer-.10),(x0+.37,outer),(x1-.37,outer),
          (x1-.13,outer-.10),(x1,outer-.31),(x1,inner+.085),(x1-.31,inner),
          (x0+.31,inner),(x0,inner+.085))
    return xspin(z,outer,rr0)

def rail(n):
    y=(1 if n%2==0 else -1)
    if n<2:
        z=22.20;shape=((242.8,43.0,2.80,z),(243.3,43.84,3.0,z+.47),
                       (243.2,43.77,2.93,24.02),(241.50,42.04,2.40,24.14))
    else:
        z=25.0;shape=((241.5,42.04,2.40,z),(243.2,43.77,2.93,z+.11),
                       (243.3,43.84,3.0,z+1.71),(242.8,43.0,2.80,z+2.18))
    return loft(shape,(0.,y*36.30))

def arrays(R,ring=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];U=[]
    cap=lambda i:(.5+P[i,0]/345.,.5+P[i,1]/150.)
    if not ring:
        F.append(tuple(reversed(range(n))));U.extend(cap(i) for i in F[-1])
    for i in range(j if ring else j-1):
        v=(i+1)%j
        for k in range(n):
            h=(k+1)%n;F.append((i*n+k,i*n+h,v*n+h,v*n+k))
            U.extend(((i/j,k/n),(i/j,(k+1)/n),((i+1)/j,(k+1)/n),((i+1)/j,k/n)))
    if not ring:
        F.append(tuple((j-1)*n+k for k in range(n)));U.extend(cap(i) for i in F[-1])
    return P,F,U

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def mesh(name,R,mat=None,ring=False):
    P,F,U=arrays(R,ring)
    m=bpy.data.meshes.new(name);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source "+name)
    if mat:
        m.materials.append(mat);m.uv_layers.new(name="Bracken measured UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    return o

def cut(o,P,mat):
    t=mesh("Temporary removed housing volume",P)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    d=o.modifiers.new("Real through opening","BOOLEAN");d.solver="EXACT";d.object=t
    bpy.ops.object.modifier_apply(modifier=d.name);bpy.data.objects.remove(t,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for f in o.data.polygons:f.material_index=0
    recalc(o.data)

def move(ob,delta):
    P=np.asarray([tuple(v.co) for v in ob.data.vertices])*1000.
    ob.shape_key_add(name="Basis")
    m=ob.shape_key_add(name=LIFT)
    m.data.foreach_set("co",((P+np.array(delta))*.001).astype(np.float32).ravel());m.value=0.

def socket_void():
    # Wide low profile rear socket mouth; separate generic exterior contours only.
    return along_y(plate(23.8,11.72,4.32,(CONN_X,CONN_Z),49.40,15.44,.36))

def assemble(out):
    A=enamel(out);B=plain(BASEMAT,(.156,.137,.126),.54);C=plain(TRAYMAT,(.335,.255,.179),.485)
    E=plain(ROLMAT,(.220,.233,.221),.57);N=plain(NICKEL,(.476,.475,.443),.333,.77)
    D=plain(CARRIER,(.227,.260,.193),.55);SW=plain(SWMAT,(.303,.338,.224),.51)
    T=plain(INSET,(.112,.111,.100),.58);I=plain(IO,(.235,.194,.163),.57)
    F=plain(FEETMAT,(.080,.068,.063),.77)
    AM=plain(LIGHTA,(.579,.268,.092),.31);GR=plain(LIGHTB,(.359,.539,.285),.31)
    for i,(m,c) in enumerate(((AM,(.58,.286,.105)),(GR,(.322,.566,.241)))):
        nd=m.node_tree.nodes["Principled BSDF"].inputs;nd["Coat Weight"].default_value=.18
        nd["Emission Color"].default_value=(*c,1);nd["Emission Strength"].default_value=(.03,.08)[i]
    a=mesh(BOTTOM,lower_body(),B);cut(a,pathway(),B);cut(a,socket_void(),B)
    t=mesh(TOP,upper_body(),A);cut(t,pathway(),A)
    socket=mesh(SOCKET,along_y(plate(23.14,11.02,4.04,(CONN_X,CONN_Z),50.75,8.08,.61)),I)
    cut(socket,along_y(plate(17.9,6.14,2.85,(CONN_X,CONN_Z+.08),54.24,7.04,.44)),I)
    for n,x in zip(PINS,(CONN_X-4.72,CONN_X+4.72)):
        mesh(n,along_y(plate(1.76,2.63,.78,(x,CONN_Z-.06),53.70,3.20,.24)),N)
    for k,x in enumerate((-138.3,138.3)):
        b=mesh(FRAME[k],plate(13.53,30.0,3.61,(x,.27),5.92,38.78,.83),D)
        for lo,hi in ((ZL-SUPPORT_RO-.25,ZL+SUPPORT_RO+.23),(ZU-SUPPORT_RO-.23,ZU+SUPPORT_RO+PITCH+.23)):
            gap=(hi-lo)
            shape=along_y(plate(18.88,gap,min(5.65,gap*.44),(0,(hi+lo)/2),x-10.6,21.2,.38))[...,[1,0,2]]
            cut(b,shape,D)
    for up,(n,shaftname,ZTHIS) in enumerate(((LR,LS,ZL),(UR,US,ZU))):
        q=annular(ZTHIS,-124.2,124.2,R,4.085)
        r=mesh(n,q,E,True)
        a=mesh(shaftname,xspin(ZTHIS,STEEL_R,((-149.0,3.78),(-148.47,STEEL_R),(148.47,STEEL_R),(149.,3.78))),N)
        if up:move(r,(0.,0.,PITCH));move(a,(0.,0.,PITCH))
    for i,n in enumerate(BLOCK):
        x=(-138.3,138.3)[i%2];z=ZU if i<2 else ZL
        b=mesh(n,annular(z,x-7.75,x+7.75,SUPPORT_RO,SUPPORT_RI),D,True)
        if i<2:move(b,(0.,0.,PITCH))
    for i,n in enumerate(GUIDE):
        mesh(n,rail(i),D)
    tray=mesh(TRAY,loft(((213.9,59.60,6.65,18.46),(223.8,66.05,8.31,18.97),
      (225.35,67.32,8.81,19.63),(225.35,67.32,8.81,21.26),(224.7,66.67,8.49,21.84),
      (222.1,64.80,7.82,22.00)),(0.,-92.0)),C)
    mesh(STATUS,plate(41.76,9.76,4.18,(119.75,-20.09),49.79,.98,.31),T)
    for n,x,m in zip(LEDS,(113.17,124.19),(AM,GR)):
        mesh(n,plate(5.48,3.635,1.71,(x,-20.09),50.58,.65,.22),m)
    o=mesh(SLIDER,plate(27.82,12.01,4.73,(142.16,21.56),49.69,3.35,.72),SW)
    move(o,(-7.5,0.,0.))
    mesh(SWITCH,along_y(plate(17.22,8.03,3.11,(139.65,13.94),58.01,3.76,.56)),SW)
    for n,(x,y) in zip(FEET,((-135.,-42.),(135.,-42.),(-135.,42.),(135.,42.))):
        mesh(n,plate(14.8,9.82,4.0,(x,y),0.,1.85,.40),F)

def folder(tag):
    if not re.fullmatch(r"r[0-9]{2}",tag) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from house-building main")
    return Path.cwd()/"assets"/"Studio"/ASSET/tag

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def inspect(o,mode,want):
    slots=[m.material for m in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=want or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Missing actual UV or material "+o.name)
    h=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=h.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);h.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(p.calc_area()<1.e-14 for p in b.faces);v=b.calc_volume(signed=True)
    if f or n or v<=0:raise ValueError("Bad reopened solid "+str((o.name,f,n,v)))
    P=np.array([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,lim):
    v,_,_,a=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),.001*lim)
    return None if v is None else float(a)*1000.

def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(O)!=set(E):raise ValueError("Unexpected part set "+str(set(O)^set(E)))
    D={n:inspect(o,mode,E[n]) for n,o in O.items()}
    if not 336.50<np.ptp(D[TOP][0][:,0])<336.77 or max(abs(D[n][0][:,2].min()) for n in FEET)>.008:
        raise ValueError("Wrong tabletop dimensions or seating")
    B,T=D[BOTTOM][1],D[TOP][1]
    for x in (-119.3,-112.6,-105.,-75.,-31.,0.,31.,75.,105.,112.6,119.3):
        for t in (B,T):
            if ray(t,(x,66.,Z),(0,-1,0),133.) is not None:raise ValueError("A4 pouch channel not open "+str(x))
    for x in (-120.91,120.91):
        if ray(T,(x,65.,Z+.56),(0,-1,0),20.) is None:raise ValueError("Actual input width not constrained")
    for y in (-51.,-30.,30.,51.):
        gap=[]
        for lo,hi in ((GUIDE[0],GUIDE[2]),) if y>0 else ((GUIDE[1],GUIDE[3]),):
            for x in (-109.,-49.,0.,49.,109.):
                a=ray(D[lo][1],(x,y,Z),(0,0,-1),4.);b=ray(D[hi][1],(x,y,Z),(0,0,1),4.)
                if a is None or b is None or not .77<a+b<1.12:raise ValueError("Paper guidance gap wrong")
                gap.append(a+b)
    for i,n in enumerate(FRAME):
        if not D[n][1].overlap(B):raise ValueError("A roller carrier is detached from case floor")
        for j in (BLOCK[i],BLOCK[i+2]):
            if D[n][1].overlap(D[j][1]):raise ValueError("Carrier fouls moveable bearing shoulders")
    if ray(B,(CONN_X,62.,CONN_Z),(0,-1,0),9.) is not None:
        raise ValueError("Rear power opening is visually blocked")
    if ray(D[SOCKET][1],(CONN_X,62.,CONN_Z),(0,-1,0),9.) is None:
        raise ValueError("Power well is missing its recessed back")
    moved=(UR,US,BLOCK[0],BLOCK[1],SLIDER)
    for n in moved:
        k=O[n].data.shape_keys
        if k is None or k.key_blocks.get(LIFT) is None or abs(k.key_blocks[LIFT].value)>1e-5:
            raise ValueError("Missing actual release state")
    data=[]
    for k in (0.,1.):
        for n in moved:O[n].data.shape_keys.key_blocks[LIFT].value=k
        bpy.context.view_layer.update()
        G={n:inspect(O[n],mode,E[n]) for n in moved}
        rr=G[UR][1];lr=D[LR][1]
        if rr.overlap(lr):raise ValueError("Upper interferes with lower roller")
        for i,bn in enumerate(BLOCK[:2]):
            if G[bn][1].overlap(D[FRAME[i]][1]) or G[bn][1].overlap(G[US][1]):
                raise ValueError("Upper release bearing is blocked")
        paired=[]
        for x in np.linspace(-118.3,118.3,31):
            H=ray(rr,(x,0.,Z),(0,0,1),6.0);L=ray(lr,(x,0.,Z),(0,0,-1),6.0)
            if H is None or L is None or abs(H+L-(GAP+PITCH*k))>.017:
                raise ValueError("Actual editable roller gap off design "+str((x,k,H,L)))
            paired.append(H+L)
        data.append(dict(released=bool(k),roller_gap_mm=[min(paired),max(paired)],live_pouch_samples=len(paired)))
    D0=G[SLIDER][0][:,0].mean()-D[SLIDER][0][:,0].mean()
    if abs(D0+7.5)>.018:raise ValueError("Release slider no longer captured")
    report=dict(status="passed",format=mode,model_parts=len(E),nominal_a4_feed_width_mm=WIDTH,
      modeled_release_lift_mm=PITCH,actual_rollers=data,release_slider_mm=float(D0),
      scope="Geometric fit, not heating, power, laminate quality, or physical performance.")
    with (out/("h418-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def sample(out):
    N=RESOLUTION;u=((np.arange(N,dtype=np.float32)+.5)/N-.5)[None,:]*345
    v=((np.arange(N,dtype=np.float32)+.5)/N-.5)[:,None]*150
    x=u;y=v
    no=1.+.014*np.sin(x*2.4+y*.8)+.010*np.sin(y*1.7-x*.61)
    C=no[...,None]*np.array((.776,.733,.634),np.float32)
    for k in range(8):
        angle=(k-3.5)*.24+.27
        cx=(k-3.5)*16.2;cy=3.9+4.7*math.sin(k*.51)
        dx=x-cx;dy=y-cy;a=dx*math.cos(angle)+dy*math.sin(angle);b=-dx*math.sin(angle)+dy*math.cos(angle)
        leaf=np.maximum(0,1-(a/10.25)**2-(b/17.5)**2);g=np.clip(leaf*21,0,1)*(.67+.12*math.sin(k))
        C=C*(1-g[...,None])+g[...,None]*np.array([.322,.422,.284],np.float32)
    m=plain("Photo only garden chart",(.71,.65,.56),.76)
    t=m.node_tree;P=t.nodes["Principled BSDF"];q=t.nodes.new("ShaderNodeTexImage")
    q.image=save_image("Photo only garden chart shade",C,False,output=out,pack=True);t.links.new(q.outputs["Color"],P.inputs["Base Color"])
    film=plain("Photo only clear pouch film",(.96,.98,.948),.128)
    nd=film.node_tree.nodes["Principled BSDF"].inputs
    nd["Transmission Weight"].default_value=.96;nd["IOR"].default_value=1.46
    y=-91.0
    for n,w,d,t,mat in (("Photo only over-laminated card",151.6,81.,.226,m),("Photo only glossy sleeve",158.6,88.,.38,film)):
        z=23.65
        p=plate(w,d,3.8,(0.,y),z,t,.078 if t<.3 else .092)
        p[...,2]+=np.clip((p[...,1]+62.2)*.049,-1.60,1.40)
        q=mesh(n,p,mat)
        if mat==m:
            uv=[(.5+q.data.vertices[l.vertex_index].co.x/.155,
                 .5+(q.data.vertices[l.vertex_index].co.y+.091)/.087) for l in q.data.loops]
            q.data.uv_layers[0].data.foreach_set("uv",np.asarray(uv,np.float32).ravel())

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.308,-.345,.225),(0.,-.017,.022),.429),
       "detail":((.155,-.170,.088),(.073,-.038,.027),.214),
       "use":((-.272,-.327,.278),(0.,-.044,.022),.446),
       "released":((.208,.265,.178),(.065,.003,.018),.287)}
    p,t,s=V[view];img=out/(mode+"-"+view+"-"+w+".png")
    if img.exists():raise FileExistsError(img)
    sc=load(out,ASSET,mode)
    if view=="use":sample(out)
    if view=="released":
        for o in sc.objects:
            if o.name in (TOP,STATUS,SLIDER,*LEDS):o.hide_render=True
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(LIFT)
                if k:k.value=1.
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.003
    g=bpy.data.materials.get("Temporary - matte gray")
    if g:g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.274,.308,.264,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(img);bpy.ops.render.render(write_still=True)

def main(tag,a,*args):
    p=folder(tag)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|released [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
