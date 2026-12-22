"""H338 spanning bath-rim caddy. Original open-draining oak caddy with pull-out
wings, inset thyme dish and a real hinged reading support. H336 tub is a
read-only fit/display reference only and is never part of H338 deliverables.
Official visual references: Wireworks Bath Bridge Oak and Umbra Aquala.
No human safety, loading, real fit guarantee, waterproofing or bearing claim.
"""
from math import cos,pi,sin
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
from h336_freestanding_soaking_bathtub import parts as bathtub_geometry

ID="H338"
RY=.0702
RZ=.0345
HY=.0559
HZ=.0763
PADX=.408
PADYS=(-.0614,.0614)
M={}

def sp(x,p):
    return np.sign(x)*abs(x)**p

def lotto(R,closed=False):
    n=len(R[0]);K=len(R);v=[tuple(p) for r in R for p in r]
    f=[(k*n+j,k*n+(j+1)%n,((k+1)%K)*n+(j+1)%n,((k+1)%K)*n+j)
       for k in range(K if closed else K-1) for j in range(n)]
    if not closed:f.extend((tuple(reversed(range(n))),tuple(range((K-1)*n,K*n))))
    return v,f

def add(g,h):
    v,f=g;w,q=h;k=len(v);v.extend(w);f.extend(tuple(k+i for i in a) for a in q)
    return g

def rounded(a,b,r,n=13):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
            ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
            for j in range(n) for t in ((i+j/(n-1))*pi/2,)]

def board(x,y,a,b,z0,z1,r=.009):
    h=min(.0025,(z1-z0)*.29,.42*r)
    return lotto([[(x+u,y+v,z) for u,v in rounded(a-j,b-j,r-j)]
          for z,j in ((z0,h),(z0+h,0.),(z1-h,0.),(z1,h))])

def trayside(y,x,a,b,zlo,zhi):
    return board(x,y,a,b,zlo,zhi,min(.0087,.63*b))

def deck_slat(y):
    if abs(y)>.030:
        return trayside(y,0.,.3239,.00998,.0495,.0654)
    R=trayside(y,-.30245,.02145,.00998,.0495,.0654)
    return add(R,trayside(y,.08845,.23545,.00998,.0495,.0654))

def frame():
    o=([],[])
    for y in (-.110,.110):
        add(o,board(0.,y,.3350,.0119,.0383,.0662,.0097))
    for x in (-.326,.326):
        add(o,board(x,0.,.0112,.1112,.0440,.0658,.0081))
    for x in (-.276,-.155):add(o,board(x,-.007,.00514,.0448,.0473,.0654,.0033))
    return o

def axial(s,cy,cz,P,close=False,n=68):
    return lotto([[(s*x,cy+r*cos(t),cz+r*sin(t)) for j in range(n) for t in (j*2*pi/n,)]
                   for x,r in P],close)

def sleeve(sign,y):
    return axial(sign,y,RZ,((.237,.00677),(.240,.00882),(.3296,.00882),(.3331,.00730),
          (.3330,.00669),(.3306,.00649),(.24055,.00649),(.2371,.00677)),True)

def guidebase(sign,y):
    return board(sign*.281,y,.0307,.0144,.04179,.0500,.0111)

def rod(sign,y):
    return axial(sign,y,RZ,((.1834,.00372),(.1850,.00519),(.1942,.00522),
           (.4265,.00522),(.4355,.00475),(.4362,.0041)))

def endwing(sign):
    return board(sign*.414,0.,.029,.109,.0251,.0564,.0160)

def pad(sign,y):
    # A subtle bathward slope on the sculpted elastomer pads; nominal neutral model only.
    return lotto([[(sign*PADX+x,y+v,z+.029*(y+v)-(.00148 if y>0. else 0.)) for x,v in rounded(a,b,r)]
           for a,b,r,z in ((.0121,.0164,.0064,.01495),(.0132,.0177,.0073,.01604),
                    (.0140,.0183,.0076,.0177),(.01415,.0186,.0075,.0249),
                    (.0135,.0179,.0074,.0271),(.0124,.0169,.0066,.0288))])

def insert():
    V=[];F=[];ids={}
    A=.0570;B=.0390;X=-.215;Y=-.008;NC=5
    def p(x,y,z):
        q=tuple(round(c,11) for c in (x,y,z))
        if q not in ids:ids[q]=len(V);V.append((x,y,z))
        return ids[q]
    def xy(u,v,a,b):
        return X+a*u*(.79+.21*(1.-v*v)),Y+b*(v+.037*(abs(v)**3)*v*(1.-u*u))
    def index(u,v,a,b,z):
        return p(*xy(u,v,a,b),z)
    for j in range(NC):
        u0=-1+2*j/NC;u1=-1+2*(j+1)/NC
        q=((u0,-1.),(u1,-1.),(u1,1.),(u0,1.))
        R=[(a+(c-a)*t,b+(d-b)*t) for (a,b),(c,d) in zip(q,q[1:]+q[:1]) for t in np.arange(6)/6]
        LO=[index(u,v,A,B,.0638) for u,v in R];HI=[index(u,v,A,B,.0693) for u,v in R]
        x,y=xy((u0+u1)*.5,0.,A,B)
        holes=[]
        for rx,ry,z in ((.0068,.0295,.0638),(.0059,.0283,.0648),
             (.0057,.0281,.06815),(.0066,.0294,.0693)):
            H=[]
            for u,v in R:
                a,b=xy(u,v,A,B);xx=(a-x)/.012;yy=(b-y)/.041
                t=np.arctan2(yy,xx)
                H.append(p(x+rx*sp(cos(t),.73),y+ry*sp(sin(t),.62),z))
            holes.append(H)
        for k in range(24):
            l=(k+1)%24
            F.extend(((LO[k],LO[l],holes[0][l],holes[0][k]),(HI[l],HI[k],holes[-1][k],holes[-1][l])))
            for a,b in zip(holes,holes[1:]):F.append((a[k],a[l],b[l],b[k]))
    R=[(-1.+2*k/(NC*6),-1.) for k in range(NC*6)]
    R.extend((1.,-1.+2*k/6) for k in range(6))
    R.extend((1.-2*k/(NC*6),1.) for k in range(NC*6))
    R.extend((-1.,1.-2*k/6) for k in range(6))
    P=[(A,B,.0638),(.0614,.0421,.06505),(.0638,.0444,.06955),(.0662,.0466,.07893),
       (.0671,.04746,.08452),(.0661,.0468,.0876),(.0642,.0448,.0886),(.06175,.0423,.0868),
       (.06029,.04106,.0825),(.05855,.04023,.0765),(A,B,.0693)]
    Q=[[index(u,v,a,b,z) for u,v in R] for a,b,z in P]
    for i in range(len(R)):
        j=(i+1)%len(R)
        for A,B in zip(Q,Q[1:]):F.append((A[i],A[j],B[j],B[i]))
    return V,F

def roundwell():
    R=[]
    for z,r in ((.0638,.038),(.0644,.0450),(.0662,.0503),(.0690,.0524),(.0755,.0525),
        (.0790,.0510),(.0806,.0489),(.0806,.0440),(.0793,.0421),(.0771,.0413),
        (.0731,.0410),(.0711,.0393),(.07067,.0355),(.07061,.0183)):
        R.append([(.220+r*cos(t),-.005+r*sin(t),z)
                  for j in range(112) for t in (j*2*pi/112,)])
    return lotto(R)

def lowrail():
    return board(.0,-.0673,.092,.0094,.0638,.0794,.00685)

def hingeplate(sign):
    return board(sign*.111,.0581,.0237,.0162,.0636,.0732,.0101)

def collars(sign,move):
    if move:
        P=((.0769,.00426),(.0772,.0059),(.0932,.00618),(.0957,.0057),
           (.0958,.00416),(.0947,.00408),(.0774,.00408))
    else:
        P=((.0971,.00427),(.0976,.0061),(.1258,.00650),(.1304,.0058),
          (.1307,.00424),(.1296,.00408),(.0976,.00408))
    return axial(sign,HY,HZ,P,True)

def hinge_pin():
    return axial(1,HY,HZ,((-.1328,.0026),(-.1322,.0034),(-.1319,.00328),
           (.1319,.00328),(.1322,.0034),(.1328,.0026)))

def curved(P,n=12):
    Q=np.asarray(P);X=np.vstack((2*Q[0]-Q[1],Q,2*Q[-1]-Q[-2]));R=[]
    for i in range(len(Q)-1):
        a,b,c,d=X[i:i+4]
        R.extend((2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)*.5
                  for t in np.arange(n)/n)
    return np.vstack((R,Q[-1]))

def bendbar():
    P=curved(((-.0870,HY+.0035,HZ+.0035),(-.0870,HY+.0102,.0941),
       (-.0870,.0892,.1464),(-.0846,.1017,.1904),(-.0809,.1089,.2112),
       (-.0704,.1133,.2194),(-.0498,.1150,.2211),(.0489,.1150,.2208),
       (.0704,.1133,.2194),(.0809,.1089,.2112),(.0846,.1017,.1904),
       (.0870,.0892,.1464),(.0870,HY+.0102,.0941),(.0870,HY+.0035,HZ+.0035)),12)
    A=[]
    for k,p in enumerate(P):
        D=P[min(k+1,len(P)-1)]-P[max(k-1,0)];D/=np.linalg.norm(D)
        E=np.cross(D,(0.,1.,0.));E/=np.linalg.norm(E);F=np.cross(D,E)
        r=.0053+.00035*sin(pi*k/len(P))
        A.append([p+r*(E*cos(t)+F*sin(t)) for j in range(20) for t in (2*pi*j/20,)])
    return lotto(A)

def crossbar():
    return axial(1,.0993,.1843,((-.081,.0006),(-.0839,.00352),(-.0814,.00485),
                        (.0814,.00485),(.0839,.00352),(.081,.0006)))

def grab(sign):
    return board(sign*.427,0.,.0137,.0452,.0539,.0604,.0092)

def parts():
    P=[(ID+" warm white oak surrounding rectangular frame",frame(),"oak"),
       (ID+" sage inset drained wet accessories tray",insert(),"sage"),
       (ID+" integrated coffee resting well with warm grain",roundwell(),"oak"),
       (ID+" contoured low front book sill",lowrail(),"oak"),
       (ID+" one continuous formed foldaway book support",bendbar(),"brass"),
       (ID+" horizontal protective reading back bar",crossbar(),"brass"),
       (ID+" true through axle across folding support",hinge_pin(),"dark")]
    P.extend((ID+f" oak open drain deck slat {i}",deck_slat(y),"oak")
                    for i,y in enumerate((-.084,-.056,-.028,0.,.028,.056,.084),1))
    for sign,side in ((-1,"left"),(1,"right")):
        P.extend(((ID+f" {side} sliding wing oak palm board",endwing(sign),"oak"),
                  (ID+f" {side} sliding wing recessed finger keeper",grab(sign),"dark"),
                  (ID+f" {side} stationary hinge plate",hingeplate(sign),"oak"),
                  (ID+f" {side} stationary hinge barrel",collars(sign,False),"dark"),
                  (ID+f" {side} moving hinge collar",collars(sign,True),"brass")))
        for direction,y in (("front",-RY),("rear",RY)):
            P.extend(((ID+f" {side} {direction} open center guide bore",sleeve(sign,y),"dark"),
                (ID+f" {side} {direction} sleeve oak capture base",guidebase(sign,y),"oak"),
                (ID+f" {side} sliding wing {direction} solid pole",rod(sign,y),"brass")))
        for direction,y in zip(("front","rear"),PADYS):
            P.append((ID+f" {side} sliding wing {direction} silicone bath contact",pad(sign,y),"rubber"))
    return P

def materials(out):
    for k,n,c,r,m in (
      ("oak","natural pale honey white oak",(.601,.422,.248),.52,.0),
      ("sage","dusty thyme satin wet-tray insert",(.170,.263,.205),.57,.0),
      ("brass","muted burnt champagne sliding fittings",(.391,.272,.158),.42,.71),
      ("dark","dark antique copper guide barrels",(.161,.105,.070),.48,.61),
      ("rubber","dense shade moss soft pad",(.105,.154,.109),.73,.0)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.32
        M[k]=q
    T=out/"textures";T.mkdir();U=np.linspace(0,1,2048,dtype=np.float32)[None,:];V=U.T
    x=V+.023*np.sin(2*pi*(1.18*U+.72*V))+.006*np.cos(2*pi*(5.17*U+.33*V))
    G=.940+.048*np.cos(2*pi*(8*x+.52*U))-.147*(.5+.5*np.sin(2*pi*(31*x+.43*U)))**8
    G+=.062*np.sin(2*pi*(97*x+1.03*U))-.042*(.5+.5*np.sin(2*pi*(144*x+22*U)))**7
    A=np.stack((.742*G,.597*G,.422*G),axis=-1)
    pa=image_from_values(ID+" long grain white oak albedo",A,T/"light-white-oak.png","sRGB")
    pb=image_from_values(ID+" open-pore oil roughness",.52+.046*np.sin(2*pi*(59*x+.13*U))+
                     .021*np.cos(2*pi*(181*x+.73*U)),T/"oil-wood-rough.png","Non-Color")
    pc=image_from_values(ID+" olive tray micrograin",.57+.041*np.sin(2*pi*(321*U+402*V))*
                     np.cos(2*pi*(482*V-393*U)),T/"muted-thyme-rough.png","Non-Color")
    pd=image_from_values(ID+" warm machined brass satin",.44+.032*np.sin(2*pi*(277*U+342*V))+
                     .031*np.cos(2*pi*(573*U-168*V)),T/"bronze-satin-rough.png","Non-Color")
    for k,im,s in (("oak",pa,"Base Color"),("oak",pb,"Roughness"),("sage",pc,"Roughness"),
                 ("brass",pd,"Roughness"),("dark",pd,"Roughness")):
        nt=M[k].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs[s])

def raw_mesh(n,g):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o)
    for p in d.polygons:p.use_smooth=len(p.vertices)==4
    return o

def mesh(n,g,k):
    o=raw_mesh(n,g);d=o.data;d.materials.append(M[k]);UV=d.uv_layers.new(name="Span-axis white oak grain")
    for p in d.polygons:
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            UV.data[j].uv=(.50+x/.989+.66*z*p.normal.x,.48+y/.260+.52*z*p.normal.y)
    return o

def fit_sources(out,sc):
    # Imported audit-complete real GLB preferred. The same independently authored
    # H336 geometry is a disclosed fallback while its published revision cooks.
    root=out.parents[1]/"H336"
    if root.exists():
        for r in sorted(root.glob("r*"),reverse=True):
            p=r/"H336.glb"
            if not (p.is_file() and (r/"audit-blend.json").is_file() and (r/"audit-glb.json").is_file()):continue
            prior=set(sc.objects)
            bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
            O=[o for o in sc.objects if o not in prior and o.type=="MESH"]
            for o in O:o.name="Temporary "+o.name
            bpy.context.view_layer.update()
            if len(O)!=7:raise ValueError("audited H336 reference component count is unexpected")
            return O,"audited H336 "+r.name+" GLB"
    O=[]
    for n,g,k in bathtub_geometry():
        o=raw_mesh("Temporary "+n,g)
        mat=bpy.data.materials.new("Temporary H336 reference ceramic "+k)
        mat.use_nodes=True
        p=mat.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=(.521,.399,.281,1.) if k in ("basin","exterior") else (.262,.166,.111,1.)
        p.inputs["Roughness"].default_value=.54 if k in ("basin","exterior") else .63
        o.data.materials.append(mat);O.append(o)
    bpy.context.view_layer.update()
    return O,"same H336 source geometry (audited GLB not present)"

def tree(o,m=None):
    if m is None:m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def fit(out,sc,d,keep=False):
    ref,src=fit_sources(out,sc)
    tb=[tree(o) for o in ref]
    basin=tree(next(o for o in ref if "inner stone liner" in o.name))
    p0=[o for n,o in d.items() if "silicone bath contact" in n]
    result=[]
    for o in p0:
        sign=-1 if "left" in o.name else 1
        y0=PADYS[0] if "front" in o.name else PADYS[1]
        U=tree(o)
        row=[]
        for x in (sign*PADX-.006,sign*PADX,sign*PADX+.006):
            for y in (y0-.0074,y0,y0+.0074):
                h=basin.ray_cast((x,y,.805),(0.,0.,-1.),.42)[0]
                k=U.ray_cast((x,y,.005),(0.,0.,1.),.039)[0]
                if not (h is not None and k is not None and h.z>.568):
                    raise ValueError(f"bath bridge pad misses actual bath rim {o.name,x,y,h,k}")
                row.append(h.z-k.z)
        result.append(row)
    z=max(max(q) for q in result)+.00082
    W=Matrix.Translation((0.,0.,z))
    for o in d.values():
        placed=tree(o,W@o.matrix_world)
        if any(placed.overlap(t) for t in tb):
            raise ValueError(f"mounted H338 caddy crosses real H336 rim geometry: {o.name}")
    gg=[z-max(r) for r in result]
    if max(gg)> .0078:
        raise ValueError(f"shim-free showroom placement has one foot too far from rim {gg}")
    A=dict(fit_reference=src,actual_pad_contact_sample_count=sum(len(q) for q in result),
        pad_collection_clearance_mm=[round(a*1e3,4) for a in gg],
        actual_bath_reference_surface_crossings=0,display_world_raise_mm=round(z*1e3,4),
        geometry_only_not_load_or_all_bathtub_fit=True)
    if keep:
        for o in d.values():o.matrix_world=W@o.matrix_world
    else:
        for o in ref:bpy.data.objects.remove(o,do_unlink=True)
    return A

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Original adjustable over-bath bridge with caged fixed bath pads, actual open inset, articulated rods and book rest. H336 is optional read-only placement reference, never bundled. No universal fit, slip, support, manufacturing, waterproofing or load claims."
    O[0]["reference"]="Official Wireworks Bath Bridge Oak and Umbra Aquala Bath Caddy only as product function photographs. Original materials, holes, arm structure and reading support."
    bpy.context.view_layer.objects.active=O[0];bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update();D={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(D)!=40:raise ValueError(f"missing slats, tubes, crank or feet: {len(D)}")
    return sc,D

def motion(a):
    T=Matrix.Translation((0.,HY,HZ))
    return T@Matrix.Rotation(a*pi/180,4,"X")@T.inverted()

def moving(n):
    return any(k in n for k in ("formed foldaway","back bar","moving hinge collar"))

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        b=bmesh.new();b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if not o.data.uv_layers.active or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-14 for f in b.faces):
            raise ValueError(f"real reopened caddy part invalid {n}")
        if "drained wet" in n and len(b.verts)-len(b.edges)+len(b.faces)!=-8:
            raise ValueError("five fixture insert drains lost as true topological passages")
        nv+=len(b.verts);b.free()
    dim=np.ptp(np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (879.<dim[0]<896. and 235.<dim[1]<249. and 197.<dim[2]<215.):
        raise ValueError(f"caddy installed geometry envelope mismatch {dim}")
    O=lambda s:next(o for n,o in obs.items() if s in n)
    B=lambda s:tree(O(s))
    inset=B("drained wet");whole=[tree(o) for n,o in obs.items() if "deck slat" in n]
    areas=[]
    drain_blockers=whole+[B('oak surrounding')]
    for x in np.linspace(-.2606,-.1694,5):
        for y in (-.022,-.008,.006):
            if any(T.ray_cast((x,y,.105),(0.,0.,-1.),.066)[0] is not None for T in [inset]+drain_blockers):
                raise ValueError("actual drainage slit in organizer is blocked")
            areas.append(1)
    slats=0
    for x in (-.134,0.,.136):
        for y in (-.070,-.042,-.014,.014,.042,.070):
            if any(T.ray_cast((x,y,.080),(0.,0.,-1.),.040)[0] is not None for T in whole):
                raise ValueError("slats have closed gaps")
            slats+=1
    clearance=[];slider=0
    for sign,side in ((-1,"left"),(1,"right")):
        props=[o for n,o in obs.items() if f"{side} sliding wing" in n]
        guide0=[B(f"{side} {s} open center") for s in ("front","rear")]
        wing=B(f"{side} sliding wing oak palm")
        for s in ("front","rear"):
            if not wing.overlap(B(f"{side} sliding wing {s} silicone")):
                raise ValueError(f"actual lower foot is not captured by its oak wing {side,s}")
        for j,s in enumerate(("front","rear")):
            shaft=B(f"{side} sliding wing {s} solid pole");y=(-RY,RY)[j]
            if not shaft.overlap(wing) or not guide0[j].overlap(B(f"{side} {s} sleeve oak")):
                raise ValueError(f"actual guide or pole lacks the intended attached support {side,s}")
            for x in (.255,.276,.302,.326):
                p=guide0[j].ray_cast((sign*x,y,RZ),(0,1,0),.015)[0]
                q=shaft.ray_cast((sign*x,y,RZ),(0,1,0),.015)[0]
                if p is None or q is None or not .00093<p.y-q.y<.00184:
                    raise ValueError("actual telescopic joint is missing real radial clearance")
                clearance.append((p.y-q.y)*1e3)
        overlap_with=[B("oak surrounding"),*whole,*guide0,B(f"{side} front sleeve oak"),B(f"{side} rear sleeve oak")]
        for dx in (-.043,-.036,-.026,-.012,0.,.017,.027):
            W=Matrix.Translation((sign*dx,0.,0.))
            if any(tree(o,W@o.matrix_world).overlap(b) for o in props for b in overlap_with):
                raise ValueError(f"sliding caddy assembly has an actual obstruction {side,dx}")
            slider+=1
    H=B("through axle")
    hinges=0
    for sign,side in ((-1,"left"),(1,"right")):
        for label,x in (("stationary hinge barrel",.109),("moving hinge collar",.084)):
            Y=B(f"{side} {label}")
            a=Y.ray_cast((sign*x,HY,HZ),(0,1,0),.009)[0]
            b=H.ray_cast((sign*x,HY,HZ),(0,1,0),.009)[0]
            if a is None or b is None or not .00051<a.y-b.y<.00130:
                raise ValueError("hinge lost through-axis sleeve")
            hinges+=1
    stationary=[B("contoured low front"),B("wet accessories"),B("resting well"),*whole,
                B("left stationary hinge barrel"),B("right stationary hinge barrel")]
    moves=0
    for a in (0.,26.,53.,80.,97.,104.):
        W=motion(a)
        if any(tree(o,W@o.matrix_world).overlap(S) for n,o in obs.items() if moving(n) for S in stationary):
            raise ValueError(f"actual raised reading cradle hits the fixed bridge {a}")
        moves+=1
    placement=fit(out,sc,obs)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            m,v,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(l))
        if len(d.get("images",[]))!=4 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("grain and finish PBR not embedded")
    return dict(format=fmt,world_dimensions_mm=dim.round(3).tolist(),actual_editable_meshes=len(obs),
        welded_vertices=nv,physical_open_insert_rays=len(areas),physical_deck_slit_rays=slats,
        actual_slide_envelopes_noninterfering=slider,actual_minimum_measured_slide_clearance_mm=round(min(clearance),4),
        actual_open_axle_bore_locations=hinges,independently_tested_fold_positions=moves,**placement)

def render(out,fmt,view,px,spp):
    p=out/f"{fmt}-{view}-{px}.png"
    if p.exists():raise FileExistsError(p)
    sc,obs=load(out,fmt);camera=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    M=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    M.inputs["Base Color"].default_value=(.118,.092,.074,1.)
    M.inputs["Roughness"].default_value=.91;M.inputs["Specular IOR Level"].default_value=.22
    floor.location.z=.01235
    z=0.
    if view=="mounted":
        P=fit(out,sc,obs,True);floor.location.z=.0022;z=P["display_world_raise_mm"]*.001
        print("H338 mount capture "+json.dumps(P),flush=True)
    elif view=="mechanism":
        # Actual assembly, rotated to expose the metal pair and the open bores.
        W=Matrix.Rotation(-.64,4,"X")
        for n,o in obs.items():
            T=Matrix.Translation((.021,0.,0.)) if "right sliding wing" in n else Matrix.Identity(4)
            o.matrix_world=W@T@o.matrix_world
        floor.location.z=min((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)-.00043
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.61 if view!="mounted" else -1.42
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.16
    w.inputs["Color"].default_value=(.231,.201,.176,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.93,-.86,.827+z);o.data.energy=111 if view!="mounted" else 160
            o.data.size=.72;o.data.size_y=.268;o.data.color=(1.,.936,.865)
        elif o.location.y>0:
            o.location=(.747,.756,.855+z);o.data.energy=71 if view!="mounted" else 116
            o.data.size=.64;o.data.size_y=.204;o.data.color=(.869,.929,1.)
        else:
            o.location=(.764,-.750,.592+z);o.data.energy=34
            o.data.size=.62;o.data.size_y=.46
        orient(o,(0.,0.,.086+z))
    V={"hero":((.466,-.693,.693),(0.,.01,.111),1.042,.77),
       "mechanism":((.610,-.511,.278),(.309,-.001,.023),.443,.80),
       "mounted":((1.00,-1.46,1.83),(0.,.078,z+.055),1.4,.96)}
    pos,aim,s,r=V[view];camera.location=pos;orient(camera,aim);camera.data.type="ORTHO";camera.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","mechanism","mounted"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("pass the actual project root")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
