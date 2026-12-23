"""H374 'Pollen', an inert at-home gel manicure lamp appliance prop.

The duplicated inverted brush-drying rack is not produced. This is an
original compact nail appliance appearance: true open hood, movable dry
sample tray, fixed rear shell and unpowered decorative lens inserts.
No wiring, emissions, spectra, activation, exposure, performance, safety
or human application data. Studio swatches are never part of the asset.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,acos
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H374"
DOME="warm white open full-hand appliance hood"
LINER="muted plum inner return below open hood"
REAR="arched rear solid side of chamber"
TRAY="rear-less removable sage inspection tray"
GLASS="dark unpowered glass indicator face"
XRAIL=.08525
O={}
REFS="https://leminimacaron.eu/products/le-pro-professional-maxi-lamp ; https://www.opi.com/products/gel-lamps-opi-star-light-gel-lamp"

def loops(P,fn,n=192,close=True):
    V=[fn(z,r,2*pi*a/n) for z,r in P for a in range(n)];F=[];U=[]
    J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for j in range(n):
                k=(j+1)%n;F.append((i*n+j,i*n+k,c))
                U.append(tuple((.5+.453*cos(2*pi*t/n),.5+.453*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return V,F,U

P0=(
 (-.0790,.08744,.05517,.00616),(-.07827,.08875,.05675,.00585),(-.07702,.08960,.05814,.00561),
 (-.07527,.09059,.05986,.00546),(-.07246,.09112,.06118,.00539),(-.06884,.09163,.06258,.00535),
 (-.06323,.09210,.06346,.00536),(-.05506,.09281,.06478,.00539),(-.04497,.09366,.06569,.00545),
 (-.03287,.09388,.06631,.00549),(-.01979,.09370,.06662,.00557),(-.00519,.09372,.06653,.00572),
 (.00898,.09361,.06605,.00577),(.02282,.09301,.06558,.00581),(.03538,.09263,.06443,.00589),
 (.04666,.09192,.06299,.00599),(.05622,.09125,.06104,.00606),(.06317,.09013,.05866,.00613),
 (.06767,.08918,.05618,.00621),(.07090,.08811,.05379,.00635),(.07290,.08666,.05181,.00666),
 (.07410,.08511,.04984,.00703),(.07448,.08357,.04796,.00777))

def f0(y,w,h,z,t):
    a=cos(t);b=sin(t)
    return np.array((w*a*(1.+.018*b*b),y,z+h*max(0.,b)**.725))

def outer(y,t,inner=False):
    P=np.asarray(P0);v=[np.interp(y,P[:,0],P[:,j]) for j in range(1,4)]
    if inner:v[0]-=.00594;v[1]-=.0067;v[2]+=.00092
    return f0(y,*v,t)

def arch_shell(S,fn,N=165):
    J=len(S);V=[];F=[];U=[];K=J*N
    for side in (0,1):
        for j,y in enumerate(S):
            V.extend(tuple(fn(y,t,side)) for t in np.linspace(0.,pi,N))
    for j in range(J-1):
        for i in range(N-1):
            a=j*N+i;b=a+1;c=a+N+1;d=a+N
            uv=((i/(N-1),j/(J-1)),((i+1)/(N-1),j/(J-1)),
                ((i+1)/(N-1),(j+1)/(J-1)),(i/(N-1),(j+1)/(J-1)))
            F.extend(((a,b,c,d),(d+K,c+K,b+K,a+K)));U.extend((uv,uv[::-1]))
    e=list(range(N))+[j*N+N-1 for j in range(1,J)]+[(J-1)*N+i for i in range(N-2,-1,-1)]+[j*N for j in range(J-2,0,-1)]
    for i,a in enumerate(e):
        b=e[(i+1)%len(e)];F.append((a,a+K,b+K,b));U.append(((i/len(e),.08),(i/len(e),.86),((i+1)/len(e),.86),((i+1)/len(e),.08)))
    return V,F,U

def dome():
    S=[p[0] for p in P0]
    return arch_shell(S,lambda y,t,k:outer(y,t,k),184)

def liner():
    S=np.linspace(-.0709,.0648,28)
    def fn(y,t,s):
        P=outer(float(y),t,True)
        q=-.00125 if s==0 else .00077
        P+=q*np.array((.955*cos(t),.0,sin(t)))
        return P
    return arch_shell(S,fn,166)

def back():
    A=((.0561,.0802,.05360,.0055),(.0573,.0819,.05460,.0053),(.0590,.0831,.05522,.0053),
       (.06150,.0839,.0550,.0054),(.06435,.08404,.05437,.0054),(.06635,.08413,.05302,.0055),
       (.06835,.08409,.05115,.0056),(.06948,.08303,.0493,.00605),(.07002,.08205,.04798,.00655))
    # A closed half-oval back with both ends capped. Nodes along the flat
    # heel contribute physical curvature to the edge rather than a plane decal.
    V=[];U=[];F=[];N=196;A0=np.linspace(0.,pi,N)
    for y,r,h,z in A:
        V.extend(tuple(f0(y,r,h,z,t)) for t in A0)
        V.extend((x,y,z+.00028*sin(pi*u)) for u in np.linspace(.96,.04,25) for x in (r*(1.-2.*u),))
    L=N+25;J=len(A)
    for i in range(J-1):
        for j in range(L):
            k=(j+1)%L;F.append((i*L+j,i*L+k,(i+1)*L+k,(i+1)*L+j))
            U.append(((j/L,i/J),((j+1)/L,i/J),((j+1)/L,(i+1)/J),(j/L,(i+1)/J)))
    for i in (0,J-1):
        c=len(V);V.append(tuple(np.mean(V[i*L:(i+1)*L],axis=0)))
        for j in range(L):
            F.append((i*L+j,i*L+(j+1)%L,c));U.append(((j/L,.21),((j+1)/L,.61),(.52,.78)))
    return V,F,U

def ovalbox(x,y,P,n=128):
    def f(z,V,a):
        A,B,E=V;c=cos(a);s=sin(a)
        r=(abs(c/A)**E+abs(s/B)**E)**(-1./E)
        return x+r*c,y+r*s,z
    return loops(P,f,n,False)

def rail(s,upper):
    x=XRAIL*s
    z=.01425 if upper else .00560
    return ovalbox(x,-.00323,((z-.00143,(.00362,.0518,2.6)),
        (z-.0012,(.00533,.0546,2.73)),(z-.00055,(.00634,.0554,2.74)),
        (z+.00032,(.00666,.05552,2.74)),(z+.00091,(.00638,.05520,2.72)),
        (z+.00149,(.00547,.05409,2.68)),(z+.00168,(.00455,.0520,2.62))),148)

def tray():
    P=((.00739,.908),(.00755,.958),(.00804,.986),(.00881,1.),(.00977,.999),
        (.01046,.990),(.01095,.975),(.01121,.936),(.01148,.860),(.01157,.732),
        (.01158,.547),(.01158,.362),(.01158,.193),(.01159,.079))
    def q(z,r,t):
        a=cos(t);b=sin(t)
        d=(abs(a/.08065)**3.45+abs(b/.06415)**3.45)**(-1./3.45)
        x=r*d*a;y=-.01225+r*d*b+.0056*r*max(0.,-b)**23
        h=z+.00064*(r**3)*max(0.,-b)**2
        return x,y,h
    return loops(P,q,248,False)

def ground(s,y):
    z=.00536
    return ovalbox(s*.08721,y,((0.,(.00221,.0031,2.5)),(.0002,(.0031,.0047,2.64)),
       (.00061,(.00369,.00549,2.72)),(.00144,(.0039,.00570,2.73)),(.00258,(.00401,.00569,2.73)),
       (z,(.00391,.0056,2.64)),(.0066,(.0037,.0054,2.59)),(.0071,(.0027,.0042,2.53))),112)

LSET=tuple(
    [(y,a) for y in (-.049,-.017,.017,.045) for a in (47*pi/180,90*pi/180,133*pi/180)]
    +[(.045,69*pi/180),(.045,111*pi/180)])
def lens(i,bezel):
    y,a=LSET[i]
    cen=outer(y,a,True);N=np.asarray((cos(a),0.,sin(a)));U=np.asarray((-sin(a),0.,cos(a)));V=np.array((0.,1.,0.))
    if bezel:
        P=((- .00243,.00318),(-.00155,.00324),(-.00029,.00327),(.00095,.00324),(.00161,.00354),
           (.00161,.00435),(.00126,.00555),(.00043,.00575),(-.00040,.00566),(-.00144,.00527),
           (-.00230,.00475),(-.00264,.00410),(-.00262,.00363))
    else:
        P=((- .00302,.00106),(-.00292,.00176),(-.00271,.00240),(-.00234,.00289),
           (-.00175,.00317),(-.00104,.00332),(-.00046,.00339),(.00019,.00335),
           (.00094,.00321),(.00120,.00282),(.00120,.00174))
    return loops(P,lambda z,r,t:tuple(cen+N*z+r*(U*cos(t)+V*sin(t))),106,bezel)

def top_pad(x,y,k):
    P=np.asarray(P0);w=float(np.interp(y,P[:,0],P[:,1]))
    zz=outer(y,acos(max(-.99,min(.99,x/w))),False)[2]
    if k==0:
        a,b=.0175,.00885
        Q=((-.00098,.74),(-.00059,.863),(-.00019,.967),(.00018,1.),
           (.00062,.987),(.00094,.943),(.00115,.85),(.00123,.62),(.00124,.33))
    else:
        a,b=.0062,.00436
        Q=((-.00081,.59),(-.00058,.79),(-.00021,.95),(.00022,1.0),(.00066,.983),
           (.00111,.922),(.00146,.807),(.00162,.646),(.00168,.33))
    return ovalbox(x,y,[(zz+z,(r*a,r*b,3.06)) for z,r in Q],138)

def spec():
    L=[(DOME,2),(LINER,2),(REAR,2),(TRAY,2),(GLASS,2)]
    L.extend((f"{s} {u} guide rail",2) for s in ("left","right") for u in ("lower","upper"))
    L.extend((f"ground contact {i:02}",2) for i in range(1,5))
    L.extend((f"unpowered tactile key {i:02}",2) for i in range(1,4))
    for i in range(1,len(LSET)+1):L.extend(((f"unpowered decorative lens {i:02}",2),(f"passive inset lens bezel {i:02}",0)))
    return {ID+" "+k:v for k,v in L}

def parts():
    for n,g,k,w in ((DOME,dome,"oat",2),(LINER,liner,"lining",2),(REAR,back,"lining",2),(TRAY,tray,"sage",2)):
        yield ID+" "+n,g(),k,w
    for s,k in ((-1.,"left"),(1.,"right")):
        for f,u in ((False,"lower"),(True,"upper")):
            yield ID+f" {k} {u} guide rail",rail(s,f),"sage",2
    for i,(s,y) in enumerate(((-1.,-.054),(1.,-.054),(-1.,.053),(1.,.053)),1):
        yield ID+f" ground contact {i:02}",ground(s,y),"foot",2
    yield ID+" "+GLASS,top_pad(0.,.016,0),"glass",2
    for i,x in enumerate((-.027,0.,.027),1):
        yield ID+f" unpowered tactile key {i:02}",top_pad(x,-.004,1),"clay",2
    for i in range(len(LSET)):
        yield ID+f" unpowered decorative lens {i+1:02}",lens(i,False),"lens",2
        yield ID+f" passive inset lens bezel {i+1:02}",lens(i,True),"glass",0

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1392,dtype=np.float32)[None,:];v=np.linspace(0.,1.,691,dtype=np.float32)[:,None]
    a=.615+.029*np.cos(2.*pi*(175*u+142*v))+.024*np.sin(2.*pi*(176*u-236*v))+.014*np.cos(2.*pi*(289*u+209*v))
    b=.572+.038*np.cos(2.*pi*(99*u+25*v))+.024*np.sin(2.*pi*(242*u-31*v))
    A=image_from_values(ID+" glazed-touch oatshell fine dry roughness",a,T/"housing-satin-rough.png","Non-Color")
    B=image_from_values(ID+" dark chamber and sage slide texture",b,T/"liner-tray-rough.png","Non-Color")
    for k,n,c,r,m,x in (
        ("oat","creamy oat satin shell",(.432,.346,.248),.61,.014,A),
        ("lining","plum cocoa unpowered inner shell",(.139,.086,.087),.52,.164,B),
        ("sage","warm eucalyptus molded guide and tray",(.131,.238,.193),.62,.012,B),
        ("foot","cocoa graphite unpowered footing",(.063,.047,.039),.723,.018,None),
        ("clay","cinnamon push-key shapes",(.361,.139,.087),.62,.025,A),
        ("glass","quiet dark burgundy unpowered screen and bezel",(.114,.074,.084),.44,.143,None),
        ("lens","muted amber frosted unpowered plastic lens detail",(.444,.248,.121),.51,.038,None)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.24;p.inputs["Emission Strength"].default_value=0.
        if x:
            q=w.nodes.new("ShaderNodeTexImage");q.image=x;w.links.new(q.outputs["Color"],p.inputs["Roughness"])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H374 molded hood, dead lenses and removable tray UV")
    d.materials.append(O[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for a,uv in zip(p.loop_indices,U[j]):L.data[a].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def get(O,k):
    p=[o for n,o in O.items() if k in n]
    if len(p)!=1:raise ValueError(f"missing or duplicate {k}")
    return p[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def pose_tree(o,dy=0.):
    d=Vector((0.,dy,0.))
    return BVHTree.FromPolygons([o.matrix_world@v.co+d for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def assess(M,T):
    D=get(M,DOME);B=get(M,REAR);I=get(M,LINER);P=get(M,TRAY)
    for a,b,n in ((D,B,"molded back joining outer shell"),(D,I,"literal fixed inner return"),(I,B,"back closes inner visible chamber"),
        (D,get(M,GLASS),"unlit top control display seated")):
        if not a.overlap(b):raise ValueError(n)
    C={}
    for s,k in ((-1,"left"),(1,"right")):
        a=get(M,k+" lower guide rail");b=get(M,k+" upper guide rail")
        if not D.overlap(a) or not D.overlap(b):raise ValueError(f"side guide assembly fell away {k}")
        C[s]=(a,b)
    for i in range(1,5):
        a=get(M,f"ground contact {i:02}")
        if not D.overlap(a) and not any(q[0].overlap(a) for q in C.values()):raise ValueError(f"ground pad not attached below device {i}")
    for i in range(1,4):
        if not D.overlap(get(M,f"unpowered tactile key {i:02}")):raise ValueError(f"floating top key {i}")
    for i in range(1,len(LSET)+1):
        x=get(M,f"unpowered decorative lens {i:02}");y=get(M,f"passive inset lens bezel {i:02}")
        if not I.overlap(y) or not y.overlap(x):raise ValueError(f"unattached decorative plastic/lens pair {i}")
    Y=[]
    for y in (0.,-.004,-.010,-.017,-.024,-.033,-.042,-.053,-.064,-.076,-.088,-.101,-.118,-.133,-.146):
        R=T(y)
        if any(g.overlap(R) for g in (D,I,B,*[u for q in C.values() for u in q])):
            raise ValueError(f"nominal inert carrier binds during dry removal {y}")
        Y.append(y*1e3)
    # Real geometric window into the chamber, termination is the real rear
    # wall. This only checks the dry access hole, never rays from emitters.
    b0=[]
    for x in np.linspace(-.066,.066,17):
        for z in np.linspace(.016,.033,9):
            p=(x,-.098,z)
            if any(q.ray_cast(p,(0.,1.,0.),.139)[0] is not None for q in (D,I)):
                raise ValueError(f"front shell blocks geometric access bay {x,z}")
            a=B.ray_cast(p,(0.,1.,0.),.184)[0]
            if a is None or not .054<a[1]<.073:raise ValueError("not an actual closed rear chamber wall")
            b0.append((a[1]-p[1])*1e3)
    gaps=[]
    for s,k in ((-1,"left"),(1,"right")):
        R=C[s][0]
        for x in np.linspace(.07945,.07990,6)*s:
            for y in np.linspace(-.024,.004,9):
                a=R.ray_cast((x,y,.021),(0.,0.,-1.),.020)[0]
                b=P.ray_cast((x,y,.003),(0.,0.,1.),.013)[0]
                if a is None or b is None or not .00031<b[2]-a[2]<.00272:
                    raise ValueError(f"false sliding support or dry clearance out of range {s,x,y,a,b}")
                gaps.append((b[2]-a[2])*1e3)
    return {"full_dry_aperture_through_to_rear_rays":len(b0),"front_probe_to_fixed_rear_mm":[min(b0),max(b0)],
         "rigid_removable_tray_path_y_mm":Y,"rail_clearance_witnesses":len(gaps),
         "dry_guide_gap_under_tray_mm":[min(gaps),max(gaps)],
         "decorative_inactive_lens_pairs":len(LSET),"powered_or_emissive_components":0}

def audit(out,fmt):
    sc,OB=load(out,fmt);target=spec()
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid enclosed physical display appliance component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)))
        for m in o.data.materials:
            if m.node_tree:
                for node in m.node_tree.nodes:
                    if node.type=="EMISSION":raise ValueError("unpowered model must not export emissive geometry")
                    if node.type=="BSDF_PRINCIPLED":
                        shade=node.inputs["Emission Color"];e=node.inputs["Emission Strength"]
                        if (e.is_linked or e.default_value>.000001) and (shade.is_linked or max(shade.default_value[:3])>.000001):
                            raise ValueError("unpowered model must not export emissive geometry")
    dm=np.ptp(A,axis=0)*1e3
    if not (185.<dm[0]<192. and 150.<dm[1]<157. and 72.<dm[2]<77.):
        raise ValueError(f"unexpected outer desktop appliance envelope {dm}")
    q=assess({n:tree(o) for n,o in OB.items()},lambda dy:pose_tree(get(OB,TRAY),dy))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<2 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent hardware or portable finish textures missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"desktop_shell_bounds_mm":np.round(dm,6).tolist(),
            **q,"scope":"unpowered cosmetic appliance prop; no electronics, wavelength, exposure, wiring, performance, skin or safety claims"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Unpowered gel manicure appliance silhouette, rigid inactive decorative inserts and a dry testable removable tray. No operating or safety specification."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view=="tray":
        get(OB,TRAY).location.y=-.102
        for i,(x,color) in enumerate(((-.034,(.375,.162,.122)),(.0,(.191,.134,.175)),(.034,(.461,.308,.232))),1):
            f=bpy.data.materials.new("H374 photograph only fiberglass appearance chip")
            f.use_nodes=True;f.diffuse_color=(*color,1.)
            p=f.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
            p.inputs["Roughness"].default_value=.43
            O["swatch"]=f
            q=ovalbox(x,-.108,((.01161,(.0051,.0086,2.89)),(.01174,(.0068,.012,2.86)),
                             (.01240,(.00745,.0129,2.85)),(.01331,(.00722,.01275,2.83)),
                             (.01366,(.00624,.0117,2.80)),(.01369,(.0038,.007,2.61))),96)
            model(f"H374 studio only inert color swatch {i:02}",q,"swatch",2)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    stage(OB,view);floor.location.z=-.00024
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.087,.059,.044,1.);p.inputs["Roughness"].default_value=.912
    p.inputs["Specular IOR Level"].default_value=.135
    V={"hero":((.211,-.280,.175),(.005,-.007,.035),.269,.82,-2.64,.148),
       "interior":((.023,-.178,.0045),(.000,-.036,.044),.223,.68,-2.32,.119),
       "tray":((-.214,-.298,.197),(-.001,-.042,.029),.316,.83,-2.52,.154),
       "back":((.158,.210,.156),(.005,.011,.031),.260,.82,-2.62,.136)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.136;k.inputs["Color"].default_value=(.254,.216,.185,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.05,-.64,.88) if view!="interior" else (-.54,-1.12,-.123)
            l.data.energy=432*side;l.data.size=.98*s0;l.data.size_y=.43*s0;l.data.color=(1.,.896,.811)
        elif l.location.y>0:
            o=(.72,.91,1.01) if view!="interior" else (.60,-.72,.64)
            l.data.energy=261*side;l.data.size=.84*s0;l.data.size_y=.41*s0;l.data.color=(.884,.934,1.)
        else:
            o=(1.11,-.92,.41);l.data.energy=147*side;l.data.size=.92*s0;l.data.size_y=.36*s0;l.data.color=(1.,.931,.853)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","interior","tray","back"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    q=a.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
