"""H335 floating bath-water thermometer, a static domestic display asset.
Visual references: Philips Avent SCH480/00 floating readout and Shnuggle
glance-on-top floating digital thermometers. Original river-pebble design.
Digit value is fictional and marked DEMO. No real measurement, electrical,
temperature/age guidance, watertightness or verified buoyancy claims.
"""
from math import atan2,cos,pi,sin,sqrt
from pathlib import Path
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H335"
LX,LY=-.0076,.0021
GX,GY=.0107,-.0058
NL=144
WATER=.01435
M={}

def add(g,h):
    v,f=g;w,q=h;k=len(v);v.extend(w);f.extend(tuple(k+i for i in b) for b in q)
    return g

def loft(R,closed=False):
    ns=len(R[0]);n=len(R);v=[tuple(p) for r in R for p in r]
    f=[(i*ns+j,i*ns+(j+1)%ns,((i+1)%n)*ns+(j+1)%ns,((i+1)%n)*ns+j)
       for i in range(n if closed else n-1) for j in range(ns)]
    if not closed:f.extend((tuple(reversed(range(ns))),tuple(range((n-1)*ns,n*ns))))
    return v,f

def sp(x,p):
    return np.sign(x)*abs(x)**p

def stone(t,a,b):
    x=a*sp(cos(t),.92)*(1.+.043*sin(t)+.025*sin(2*t))+.00135*sin(t)**2
    y=b*sp(sin(t),.89)*(1.-.105*cos(t)+.020*cos(3*t))-.00095*cos(2*t)
    return x,y

def screen(t,a,b):
    return LX+a*sp(cos(t),.54),LY+b*sp(sin(t),.56)

def c(t,a,b):
    return GX+a*cos(t),GY+b*sin(t)

def rings(P,close=False):
    A=[]
    for m,w,h,Z in P:
        A.append([(x,y,Z) for j in range(NL) for t in (j*2*pi/NL,)
                  for x,y in ((screen(t,w,h) if m=="lcd" else
                       stone(t,w,h) if m=="stone" else c(t,w,h)),)])
    return loft(A,close)

def upper():
    return rings([
        ("lcd",.02382,.01367,.04113),("lcd",.02362,.01361,.04223),
        ("lcd",.02363,.01363,.04409),("lcd",.02404,.01402,.04524),
        ("lcd",.02483,.01495,.04595),("lcd",.02781,.01751,.04664),
        ("lcd",.03552,.02311,.04587),("stone",.04351,.03101,.04328),
        ("stone",.04823,.03587,.04021),("stone",.05115,.03802,.03688),
        ("stone",.05279,.03908,.03441),("stone",.05361,.03972,.03137),
        ("stone",.05394,.04002,.02942),("stone",.05352,.03968,.02886),
        ("stone",.05113,.03748,.02871),("stone",.05063,.03689,.02943),
        ("stone",.05013,.03653,.03153),("stone",.04819,.03487,.03481),
        ("stone",.04346,.03092,.03768),("lcd",.03525,.02291,.04049),
        ("lcd",.02758,.01657,.04113)],True)

def lower():
    return rings([
        ("c",.0045,.0045,.0204),("c",.0120,.0101,.0204),("stone",.0233,.0167,.0202),
        ("stone",.0309,.0247,.02145),("stone",.04180,.03045,.02286),
        ("stone",.0476,.03441,.02514),("stone",.04915,.0363,.02699),
        ("stone",.05118,.03858,.02833),("stone",.05373,.03993,.02840),
        ("stone",.05412,.04014,.02793),("stone",.05423,.04029,.02597),
        ("stone",.05352,.03986,.02320),("stone",.05161,.03831,.01914),
        ("stone",.04809,.03580,.0138),("stone",.04380,.03246,.00937),
        ("stone",.03670,.02900,.00648),("stone",.03408,.02653,.00507),
        ("c",.0204,.0180,.00512),("c",.01684,.01684,.00596),
        ("c",.01543,.01543,.00688),("c",.01511,.01511,.00882),
        ("c",.01451,.01451,.01264),("c",.01266,.01266,.01505),
        ("c",.00947,.00947,.01635),("c",.00694,.00694,.01681),
        ("c",.00310,.00310,.0171)])

def welt():
    return rings([("stone",.05348,.03967,.02805),("stone",.05396,.04011,.02830),
        ("stone",.05426,.04034,.02862),("stone",.05420,.04030,.02906),
        ("stone",.05373,.03992,.02931),("stone",.05291,.03908,.02910),
        ("stone",.05261,.03879,.02854)],True)

def optic():
    return rings([("lcd",.02285,.01283,.04232),("lcd",.02322,.01324,.04289),
       ("lcd",.02322,.01324,.04465),("lcd",.02292,.01295,.04519),("lcd",.02232,.01240,.04540)])

def bezel():
    return rings([("lcd",.02340,.01340,.04506),("lcd",.02369,.01372,.04509),
        ("lcd",.02402,.01403,.04499),("lcd",.02437,.01439,.04514),
        ("lcd",.02432,.01428,.04545),("lcd",.02393,.01387,.04555),
        ("lcd",.02351,.01351,.04538)],True)

def plate():
    return rings([("lcd",.02089,.01159,.03999),("lcd",.02187,.01219,.04027),
         ("lcd",.02202,.01240,.04109),("lcd",.02175,.01228,.04134)])

def capline(a,b,r,z0,z1):
    th=atan2(b[1]-a[1],b[0]-a[0])
    p=[(CX+rho*cos(t),CY+rho*sin(t))
       for CX,CY,i in ((b[0],b[1],0),(a[0],a[1],1))
       for j in range(11) for t in (th+pi*(-.5+i+j/10),) for rho in (r,)]
    return loft([[(x,y,z0) for x,y in p],[(x,y,z1) for x,y in p]])

def digit(x,y,n):
    r=.000415;s=.00282;t=.00500
    K={"a":((-.00207,t),(.00207,t)), "g":((-.00207,0.),(.00207,0.)),
       "d":((-.00207,-t),(.00207,-t)), "f":((-s,.0043),(-s,.0007)),
       "b":((s,.0043),(s,.0007)),"e":((-s,-.0043),(-s,-.0007)),
       "c":((s,-.0043),(s,-.0007))}
    active={3:"abgcd",6:"afgedc",8:"abcdefg"}
    def f(q):return LX+x+q[0]+.096*q[1],LY+y+q[1]
    out=([],[])
    for k in active[n]:
        p,q=K[k];add(out,capline(f(p),f(q),r,.041365,.041495))
    return out

def small(type0,text,x,y,size):
    font={
     "W":[(0,1,.15,0),(.15,0,.32,.73),(.32,.73,.49,0),(.49,0,.65,1)],
     "A":[(0,0,.30,1),(.30,1,.61,0),(.12,.41,.49,.41)],
     "T":[(0,1,.64,1),(.32,1,.32,0)],
     "E":[(.59,1,.02,1),(.02,1,.02,0),(.02,0,.60,0),(.03,.51,.47,.51)],
     "R":[(.03,0,.03,1),(.03,1,.49,1),(.49,1,.60,.84),(.60,.84,.60,.65),(.60,.65,.48,.56),(.48,.56,.03,.56),(.31,.56,.59,0)],
     "D":[(.05,0,.05,1),(.05,1,.44,1),(.44,1,.60,.72),(.60,.72,.60,.26),(.60,.26,.45,0),(.45,0,.05,0)],
     "M":[(.02,0,.02,1),(.02,1,.32,.51),(.32,.51,.62,1),(.62,1,.62,0)],
     "O":[(.11,1,.51,1),(.51,1,.62,.84),(.62,.84,.62,.17),(.62,.17,.51,0),(.51,0,.11,0),(.11,0,.02,.17),(.02,.17,.02,.84),(.02,.84,.11,1)],
     "C":[(.61,.92,.46,1),(.46,1,.18,1),(.18,1,.04,.83),(.04,.83,.02,.22),(.02,.22,.15,.01),(.15,.01,.48,0),(.48,0,.61,.095)]}
    G=([],[]);w=size*(.068 if type0=="unit" else .055)
    for i,n in enumerate(text):
        for a,b,c,d in font[n]:
            A=(LX+x+size*(a+.84*i),LY+y+size*b)
            B=(LX+x+size*(c+.84*i),LY+y+size*d)
            # Meeting strokes retain closed independent relief, with 20-micron
            # nominal breaks at junctions to avoid same-mesh coincident solids.
            L=sqrt((A[0]-B[0])**2+(A[1]-B[1])**2)
            z=min(.31,w/L+.000013/L)
            a0=(A[0]+z*(B[0]-A[0]),A[1]+z*(B[1]-A[1]))
            b0=(B[0]-z*(B[0]-A[0]),B[1]-z*(B[1]-A[1]))
            add(G,capline(a0,b0,w,.041362,.041444 if type0!="unit" else .041492))
    return G

def dot(x,y,r,r0=0.):
    if r0==0.:
        return loft([[(LX+x+r*cos(t),LY+y+r*sin(t),z) for j in range(32) for t in (2*pi*j/32,)]
                    for z in (.041363,.041506)])
    return loft([[(LX+x+R*cos(t),LY+y+R*sin(t),z) for j in range(32) for t in (2*pi*j/32,)]
                 for R,z in ((r,.04136),(r,.04149),(r0,.04149),(r0,.04136))],True)

def figure():
    g=([],[])
    for x,n in ((-.01252,3),(-.00448,6),(.0078,8)):
        add(g,digit(x,.0001,n))
    add(g,dot(.00112,-.00469,.000604))
    add(g,dot(.01412,.00302,.00088,.00055))
    add(g,small("unit","C",.0144,-.00253,.00525))
    return g

def legends():
    g=([],[])
    add(g,small("legend","WATER",-.01058,.00751,.00178))
    add(g,small("legend","DEMO",-.00485,-.00921,.00166))
    return g

def cage():
    N=96
    z0=[.00122,.00188,.00318,.00430,.00652,.00883,.01097,.01277,.0144,.0158]
    ro=[.01252,.01401,.01466,.01488,.01497,.01505,.01510,.01512,.0146,.01377]
    ri=[.01091,.01188,.01257,.01277,.01277,.01285,.01285,.01283,.01248,.01189]
    X=[];F=[]
    for rr in (ro,ri):
        for i,(r,z) in enumerate(zip(rr,z0)):
            X.extend((GX+r*cos(t),GY+r*sin(t),z+.00010*sin(6*t))
                     for j in range(N) for t in (2*pi*j/N,))
    W=N*len(z0)
    cut={(i,(6+12*j+k)%N) for i in (3,4,5,6) for j in range(8) for k in range(-2,3)}
    for i in range(len(z0)-1):
        for j in range(N):
            if (i,j) in cut:continue
            l=(j+1)%N;k=(j-1)%N
            A=(i*N+j,i*N+l,(i+1)*N+l,(i+1)*N+j)
            F.extend((A,tuple(x+W for x in reversed(A))))
            for neighbor,a,b in zip(((i-1,j),(i,l),(i+1,j),(i,k)),A,A[1:]+A[:1]):
                if neighbor in cut:F.append((b,a,a+W,b+W))
    for j in range(N):
        k=(j+1)%N
        F.append((j,k,k+W,j+W));a=(len(z0)-1)*N+j;b=(len(z0)-1)*N+k
        F.append((b,a,a+W,b+W))
    return X,F

def sensor():
    return rings([("c",.00110,.0011,.00587),("c",.00210,.0021,.00638),("c",.00286,.00286,.00704),
          ("c",.00318,.00318,.0080),("c",.00320,.00320,.01480),("c",.00509,.00509,.01565),
          ("c",.00513,.00513,.01680),("c",.00493,.00493,.01820),("c",.00270,.00270,.01864)])

def skid(sign):
    p=(.034*sign,.0103 if sign<0 else .014)
    return loft([[(p[0]+x*cos(t),p[1]+y*sin(t),z+.011*x*cos(t)+.043*y*sin(t))
           for j in range(72) for t in (2*pi*j/72,)] for x,y,z in ((.0063,.00365,.00199),
          (.0076,.0047,.00242),(.00812,.00515,.00311),(.0078,.0050,.00611),
          (.0066,.0039,.01028 if sign<0 else .01062))])

def parts():
    return [(ID+" soft terracotta asymmetric upper floating housing",upper(),"shell"),
       (ID+" warm oat hollow lower floating hull",lower(),"base"),
       (ID+" muted sea sage floating seam gasket",welt(),"welt"),
       (ID+" optical readout optical cover transmitted lens",optic(),"glass"),
       (ID+" soft graphite LCD surround independent frame",bezel(),"frame"),
       (ID+" green gray reflective LCD plate",plate(),"lcd"),
       (ID+" fictional DEMO LCD segment geometry 36 and decimal",figure(),"glyph"),
       (ID+" miniature LCD water and demo legends",legends(),"glyph"),
       (ID+" underside true eight open sensor guard ports",cage(),"welt"),
       (ID+" on axis rounded exposed metal sensor bulb",sensor(),"metal"),
       (ID+" left dark rubber support landing",skid(-1),"welt"),
       (ID+" right dark rubber support landing",skid(1),"welt")]

def materials(out):
    for k,n,g,r,m in (
       ("shell","quiet matte cinnamon river shell",(.499,.252,.159),.49,.0),
       ("base","warm limestone float base",(.568,.484,.361),.57,.0),
       ("welt","deep thyme guard and seam",(.170,.261,.203),.62,.0),
       ("glass","clear reflective cover",(.935,.956,.932),.105,.0),
       ("frame","wrapped graphite display frame",(.101,.134,.108),.57,.0),
       ("lcd","warm moss matte reflective display",(.479,.562,.407),.72,.0),
       ("glyph","static black green LCD ink",(.030,.041,.025),.72,.0),
       ("metal","warm silvery temperature probe representation",(.486,.449,.367),.33,.72)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*g,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.30
        if k=="glass":
            p.inputs["IOR"].default_value=1.47;p.inputs["Transmission Weight"].default_value=.972
        M[k]=q
    t=out/"textures";t.mkdir()
    U=np.linspace(0.,1.,1024,dtype=np.float32)[None,:];V=U.T
    A=np.sin(2*pi*(191*U+173*V))*np.sin(2*pi*(224*U-229*V))
    B=np.sin(2*pi*(381*U+451*V))*np.cos(2*pi*(435*U-238*V))
    for k,v in (("shell",.49+.043*A+.015*B),("base",.57+.052*A+.029*B),("welt",.62+.035*A+.036*B)):
        q=image_from_values(ID+" "+k+" packed material roughness",v,t/(k+"-rough.png"),"Non-Color")
        nt=M[k].node_tree;x=nt.nodes.new("ShaderNodeTexImage");x.image=q
        nt.links.new(x.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def create(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();d.materials.append(M[k]);UV=d.uv_layers.new(name="Soft satin material projector")
    for p in d.polygons:
        p.use_smooth=(len(p.vertices)==4 and k!="glyph")
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            UV.data[j].uv=(.5+x/.127+.76*z*p.normal.x,.5+y/.097+.76*z*p.normal.y)
    q=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(q);return q

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[create(*p) for p in parts()]
    o[0]["scope"]="Static scene depiction. Screen lights never animate, fictional display physically labeled DEMO. No electronics or real functioning, safety guidance, water resistance or tested buoyancy."
    o[0]["references"]="Philips Avent and Shnuggle official images for above-water readout and curved floats only; independently authored housing/shape, no commercial badges or images reused."
    bpy.context.view_layer.objects.active=o[0];bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update();obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=12:raise ValueError(f"incorrect housing, sensor or readable display component count {len(obs)}")
    return sc,obs

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0;digit_islands=0
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError("malformed exported component "+n)
        if "DEMO LCD segment" in n:
            seen=set(bm.verts)
            while seen:
                Q=[seen.pop()];digit_islands+=1
                while Q:
                    v=Q.pop()
                    for e in v.link_edges:
                        q=e.other_vert(v)
                        if q in seen:seen.remove(q);Q.append(q)
        nv+=len(bm.verts);bm.free()
    if digit_islands!=27:raise ValueError(f"some LCD marks merged or disappeared {digit_islands}")
    dim=np.ptp(np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (107.<dim[0]<115. and 79.<dim[1]<87. and 43.<dim[2]<49.):
        raise ValueError(f"unexpected flotation shell silhouette {dim}")
    get=lambda s:tree(next(o for n,o in obs.items() if s in n))
    hull=get("lower floating hull");lid=get("upper floating");cover=get("transmitted lens")
    glass_ring=get("independent frame");lcd=get("reflective LCD");probe=get("metal sensor bulb");G=get("guard ports")
    ink=get("DEMO LCD segment")
    if cover.overlap(lid) or cover.overlap(lcd) or cover.overlap(ink) or cover.overlap(glass_ring):
        raise ValueError("clear lens intersects readout, chassis or frame")
    P=[]
    for x,y in ((-.014,-.005),(0.,0.),(.014,.005),(.013,-.005),(-.014,.005)):
        a=cover.ray_cast((LX+x,LY+y,.058),(0.,0.,-1.),.025)[0]
        b=lcd.ray_cast((LX+x,LY+y,.058),(0.,0.,-1.),.025)[0]
        if a is None or b is None or not .0035<a.z-b.z<.0045:
            raise ValueError("independent optical lens/reflective backing not physically present")
        P.append(a.z-b.z)
        if lid.ray_cast((LX+x,LY+y,.059),(0.,0.,-1.),.019)[0] is not None:
            raise ValueError("top housing hides digital display behind a solid panel")
    open0=0;guards=0
    for i in range(8):
        t=2*pi*(6+12*i)/96;g=(cos(t),sin(t),0.)
        for z in (.00542,.00785,.00991):
            O=(GX,GY,z)
            if G.ray_cast(O,g,.023)[0] is not None:raise ValueError("port is not open in modeled inner or outer guard")
            z0=hull.ray_cast(O,g,.021)[0]
            if z0 is not None and z0.x*g[0]+z0.y*g[1]-(GX*g[0]+GY*g[1])<.0143:
                raise ValueError("guard port is actually blocked by the outer main hull")
            open0+=1
        t=2*pi*(12*i)/96;g=(cos(t),sin(t),0.)
        if G.ray_cast((GX,GY,.0087),g,.024)[0] is None:raise ValueError("real ribs between guard ports missing")
        guards+=1
    A=[]
    for dx,dy in ((0.,0.),(.0014,0.),(-.0014,0.),(0.,.0014),(0.,-.0014)):
        q=probe.ray_cast((GX+dx,GY+dy,-.004),(0.,0.,1.),.020)[0]
        if q is None or not .0056<q.z<.0074:
            raise ValueError("modeled immersed sensor tip missing or blocked")
        A.append(q.z)
    dry=P[0];wet=WATER-max(A)
    if wet<.0065 or .044-WATER<.024:raise ValueError("fictional display waterline mis-staged")
    if not all(hull.overlap(get(q)) for q in ("left dark rubber","right dark rubber")):
        raise ValueError("actual nonslip saddles are not seated into the lower shell")
    if not probe.overlap(hull) or not G.overlap(hull) or probe.overlap(G):
        raise ValueError("actual sensor/guard mounting or mutual clearance changed")
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,n,H,k=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or n!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(H))
        if len(d.get("images",[]))!=3 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("three molded roughness textures not packed in GLB")
        lens=next(x for x in d["materials"] if "clear reflective" in x["name"])
        if lens.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.)<.95:
            raise ValueError("lens lost standard portable transmission")
    return dict(format=fmt,world_dimensions_mm=dim.round(4).tolist(),actual_meshes=len(obs),welded_vertices=nv,
        individually_collared_LCD_readout_marks=digit_islands,independent_optical_stack_samples=len(P),
        optical_cover_above_screen_mm=round(dry*1e3,3),actual_clear_detector_guard_port_rays=open0,
        actual_detector_guard_rib_rays=guards,actual_exposed_detector_tip_rays=len(A),
        sensor_below_scene_waterline_mm=round(wet*1e3,3),full_float_and_reading_not_physical_test=True)

def surface_water():
    # Render-only water geometry; analytical wakes invoke no flotation validation.
    N=135;L=.192;v=[];f=[]
    for j in range(N):
        for i in range(N):
            x=-L+2*L*i/(N-1);y=-L+2*L*j/(N-1)
            r=sqrt((x/.054)**2+(y/.040)**2)
            z=WATER+.00047*sin(15.1*(r-1.03))*np.exp(-1.90*(r-1.24)**2)+.00031*sin(102*x+153*y)+.00015*cos(188*x-96*y)
            v.append((x,y,z))
    for j in range(N-1):
        for i in range(N-1):
            p=j*N+i;f.append((p,p+1,p+N+1,p+N))
    d=bpy.data.meshes.new("Temporary analytical bath water ripple")
    d.from_pydata(v,[],f);d.update()
    for p in d.polygons:p.use_smooth=True
    m=bpy.data.materials.new("Temporary bath water as photography prop")
    m.use_nodes=True;s=m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value=(.793,.921,.871,1.)
    s.inputs["Roughness"].default_value=.107;s.inputs["IOR"].default_value=1.333
    s.inputs["Transmission Weight"].default_value=.98
    d.materials.append(m)
    o=bpy.data.objects.new("Temporary bath water",d);bpy.context.scene.collection.objects.link(o)

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    q=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    Q=q.data.materials[0].node_tree.nodes["Principled BSDF"]
    Q.inputs["Base Color"].default_value=(.095,.070,.055,1.)
    Q.inputs["Specular IOR Level"].default_value=.21;Q.inputs["Roughness"].default_value=.94
    q.location.z=.00089
    if view=="sensor":
        r=Matrix.Rotation(pi,4,"Y")
        floor=min((r@o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)
        T=Matrix.Translation((0.,0.,-floor+.00076))@r
        for o in obs.values():o.matrix_world=T@o.matrix_world
        q.location.z=.00028
    elif view=="afloat":
        surface_water();q.location.z=-.028
        Q.inputs["Base Color"].default_value=(.093,.129,.114,1.)
        Q.inputs["Roughness"].default_value=.81
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.68 if view!="sensor" else -1.84
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.13
    w.inputs["Color"].default_value=(.217,.202,.187,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.163,-.151,.152)
            o.data.energy=12.4;o.data.size=.121;o.data.size_y=.058;o.data.color=(1.,.945,.882)
        elif o.location.y>0:
            o.location=(-.044,.193,.123)
            o.data.energy=7.9 if view!="afloat" else 12.7
            o.data.size=.122;o.data.size_y=.046;o.data.color=(.854,.928,1.)
        else:
            o.location=(.165,-.176,.102)
            o.data.energy=2.25;o.data.size=.112;o.data.size_y=.083
        orient(o,(0.,0.,.024))
    focus={"hero":((.090,-.128,.211),(0.,0.,.0228),.138,.88),
       "sensor":((.114,-.159,.166),(-.006,-.002,.024),.128,.88),
       "afloat":((.145,-.190,.181),(0.,0.,.022),.176,.85)}
    pos,aim,s,r=focus[view];cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=8
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","sensor","afloat"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("pass the actual local project root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
