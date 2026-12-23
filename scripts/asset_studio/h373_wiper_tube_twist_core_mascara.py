"""H373 'Sorrel Ink': one twist-open mascara reservoir and spoolie.

Independent cosmetic package with a real hollow charge barrel, a removable
metering throat, matched dry helical closure threads, and a stem carrying
two truly wound core wires with individual tapered bristles. No pigment
formulation, lash/skin application, hygiene, load or wipe performance claim.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H373"
BARREL="hollow fluted cosmetic reservoir"
CAP="hollow tapered cap and grip"
MALE="true continuous outer male neck spiral"
FEMALE="true continuous inward thread below cap"
WIPER="inset flexible-look metering wiper with true small opening"
COLLAR="fine warm alloy shoulder ring"
STEM="long detachable cylindrical wand stem"
W1="left continuous metallic core twist"
W2="right continuous metallic core twist"
FIBRE="individual tightly trapped tapered mascara spoolie bristles"
NECK=.08062
PITCH=.00222
Z0=.07188
Z1=.01420
Z2=.04659
P0=.00246
N=624
O={}
REFS="https://www.geka-world.com/en/competences-innovations/twisted-brushes/brush-cuts-and-grindlings ; https://patentimages.storage.googleapis.com/6c/42/e9/f4cdf274652705/EP0209846A2.pdf#page=4"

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

def E(v):
    t=max(0.,min(1.,float(v)));return t*t*(3.-2.*t)

def barrel():
    P=((.00103,.00232),(.00103,.00565),(.00110,.00794),(.00137,.00903),(.00196,.00989),
       (.00285,.01041),(.00402,.01061),(.00627,.01067),(.01007,.01065),(.016,.01057),
       (.030,.01044),(.050,.01041),(.0593,.01049),(.0639,.01038),(.06667,.0098),
       (.06843,.00891),(.06978,.00776),(.07066,.00679),(.07151,.00636),(.07255,.00632),
       (.07582,.00632),(.07880,.00630),(.07991,.00625),(.08048,.00610),(.08062,.00581),
       (.08059,.00539),(.08036,.00515),(.07985,.00503),(.07776,.00494),(.0741,.00493),
       (.07161,.00499),(.06938,.00527),(.06790,.00582),(.06622,.00666),(.06423,.00743),
       (.06124,.00772),(.05677,.00777),(.044,.00770),(.026,.00768),(.0144,.00772),(.0094,.00780),
       (.00656,.00761),(.00522,.00728),(.00465,.00649),(.00438,.00498),(.00431,.00202))
    def f(z,r,a):
        q=E((r-.0080)/.0022)*E((z-.0016)/.005)*(1.-E((z-.0618)/.0062))
        rr=r+q*(.00031*cos(6*a+.21)+.000084*cos(12*a+.42))
        return(rr*cos(a),rr*sin(a),z)
    return loops(P,f,198,False)

def cap():
    G=((.07024,.00838),(.07025,.00925),(.07043,.00996),(.07083,.01044),(.07156,.01068),
       (.07263,.01077),(.07466,.01068),(.079,.01050),(.086,.01012),(.094,.00986),
       (.1021,.00963),(.1082,.00953),(.11059,.00938),(.11230,.00899),
       (.11354,.00833),(.1140,.00762),(.11419,.00622),(.11421,.00358),(.11421,.00158),
       (.11421,.00072),(.11007,.00071),(.10994,.00158),(.10922,.0040),(.10859,.00645),
       (.10756,.00728),(.10444,.00747),(.09830,.00768),(.09221,.00795),(.08588,.00823),
       (.08143,.00849),(.07802,.00828),(.07418,.00829),(.07142,.00835))
    # Two disk fans are separate caps on a common open cavity. A single
    # continuous lathe path ends on the inner roof, not across the neck.
    OUT=G[19::-1]
    IN=((.10994,.00102),(.10994,.00158),(.10922,.0040),(.10859,.00645),
       (.10756,.00728),(.10444,.00747),(.09830,.00768),(.09221,.00795),(.08588,.00823),
       (.08143,.00849),(.07802,.00828),(.07418,.00829),(.07142,.00835),(.07024,.00838))
    def f(z,r,a):
        t=E((z-.0702)/.0080)*(1.-E((z-.1088)/.0048))*E((r-.00834)/.0013)
        q=r+t*(.00023*cos(6*a+.21)+.000074*cos(12*a+.42)+.000065*cos(30*a-.32))
        return(q*cos(a),q*sin(a),z)
    return loops(OUT+IN[::-1][1:],f,204,False)

def screw(female=False):
    # The two closed sweeps share the pitch and opposite crest phase.
    # They depict a dry screw closure; no real thread compliance or seal.
    zc=Z0+(PITCH*.5 if female else 0.)
    K=444;C=(
      (.00845,-.000414),(.00842,.000414),(.00817,.000412),(.00763,.000333),
      (.00710,.000205),(.00694,.000094),(.00694,-.000085),(.00708,-.000195),
      (.00761,-.000329),(.00817,-.000410)) if female else (
      (.00615,-.000395),(.00629,-.000382),(.00669,-.000288),(.00704,-.000183),
      (.00721,-.000082),(.00724,.000058),(.00714,.000162),(.00675,.000273),
      (.00632,.000382),(.00615,.000396))
    V=[];F=[];U=[];L=len(C)
    for k,t in enumerate(np.linspace(0.,3.45*2*pi,K)):
        g=E(min(float(k)/(K*.072),float(K-1-k)/(K*.072)))
        for r,z in C:
            dr=(r-(.00841 if female else .00623))*(.08+.92*g)
            a=(.00841 if female else .00623)+dr
            V.append((a*cos(t),a*sin(t),zc+PITCH*t/(2*pi)+z*(.65+.35*g)))
    for k in range(K-1):
        for j in range(L):
            i=(j+1)%L;F.append((k*L+j,k*L+i,(k+1)*L+i,(k+1)*L+j))
            U.append(((j/L,k/K),((j+1)/L,k/K),((j+1)/L,(k+1)/K),(j/L,(k+1)/K)))
    for k in (0,K-1):
        i=len(V);V.append(tuple(np.mean(V[k*L:k*L+L],axis=0)))
        for j in range(L):
            F.append((k*L+j,k*L+(j+1)%L,i));U.append(((j/L,.42),((j+1)/L,.62),(.43,.82)))
    return V,F,U

def wiper():
    P=((.0732,.00369),(.07484,.00324),(.07592,.00278),(.07690,.002456),
       (.07735,.002375),(.07781,.00241),(.07825,.00255),(.07883,.00284),
       (.07954,.00322),(.08018,.00397),(.08070,.00452),(.08097,.00533),
       (.08086,.00567),(.08051,.00574),(.08006,.00562),(.07970,.00532),
       (.07917,.00513),(.07796,.00500),(.07661,.00499),(.07536,.00497),(.07421,.00483),
       (.07344,.00455),(.07311,.0041))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),196)

def shoulder():
    P=((.06665,.00916),(.06719,.00944),(.06776,.00929),(.06821,.00903),
       (.06824,.00923),(.06801,.00950),(.06762,.00975),(.06714,.00990),(.06676,.00984),(.06656,.00959))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),200)

def stem():
    P=((.04375,.00044),(.04401,.00075),(.04469,.00112),(.04543,.00148),
       (.04627,.00166),(.04778,.00174),(.05033,.00177),(.05940,.00181),(.07032,.00184),
       (.07781,.00184),(.08516,.00184),(.09561,.00186),(.10063,.00192),
       (.10383,.00223),(.10670,.00248),(.10837,.00250),(.10931,.00235),(.11050,.00155),(.11106,.00077))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),176,False)

def path_yarns(qs,rad,orientations,n):
    # Each fiber is a near-circular compact yarn bundle with a fine twist,
    # not a flat card, procedural shader height or disconnected louvers.
    V=[];F=[];U=[]
    for k,A in enumerate(qs):
        J=len(A);B=len(V);d=np.diff(A,axis=0)
        T=np.vstack((d[0],d[:-1]+d[1:],d[-1]));T/=np.linalg.norm(T,axis=1)[:,None]
        vectors=np.asarray(orientations[k]);base=vectors-T*np.dot(T,vectors)[:,None];base/=np.linalg.norm(base,axis=1)[:,None]
        U0=np.cross(T,base)
        g0=np.arange(n,dtype="float64")*(2*pi/n)
        g=np.arange(J,dtype="float64")[:,None]
        t0=.09*sin(k*1.65);angles=g0[None,:]+0.*g
        fun=1.+.065*np.sin(3.*angles+.88*g+t0)+.031*np.cos(5.*angles-.53*g+2*t0)
        rho=rad[k]*fun*(.81+.19*np.sin(pi*np.arange(J)/(J-1.)))[:,None]
        points=A[:,None,:]+rho[:,:,None]*(base[:,None,:]*np.cos(angles)[:,:,None]+U0[:,None,:]*np.sin(angles)[:,:,None])
        V.extend(map(tuple,points.reshape(-1,3)))
        for i in range(J-1):
            for j in range(n):
                a=(j+1)%n
                F.append((B+i*n+j,B+i*n+a,B+(i+1)*n+a,B+(i+1)*n+j))
                u=(k%7)*.071;v=(k%11)*.061
                U.append(((u+.24*j/n,v+.31*i/(J-1)),(u+.24*(j+1)/n,v+.31*i/(J-1)),
                          (u+.24*(j+1)/n,v+.31*(i+1)/(J-1)),(u+.24*j/n,v+.31*(i+1)/(J-1))))
        for i in (0,J-1):
            t=len(V);V.append(tuple(A[i]))
            for j in range(n):
                F.append((B+i*n+j,B+i*n+(j+1)%n,t))
                U.append(((j/n,.5),((j+1)/n,.72),(.5,.8)))
    return V,F,U

def corepoint(z,s):
    a=(z-Z1)*2*pi/P0+s*pi
    return np.array((.000192*cos(a),.000192*sin(a),z))

def wire(s):
    Q=np.asarray([corepoint(z,s) for z in np.linspace(Z1,Z2,446)])
    return path_yarns([Q],[.000184],[(1.,0.,0.)],11)

def seeds(i):
    t=(i+.22)/(N+.40)
    v=.014730+t*.029553
    a=(v-Z1)*2*pi/P0 + (i%2)*pi + .517*sin(1.66*i)
    b=.00330+.00159*sin(pi*t)**1.14+.00044*cos(2*pi*t+.22)+.000148*sin(2.44*i+.1)
    return v,a,b

def bristle(i,t):
    z,a,b=seeds(i);e=E(t)
    r=.000115+(b-.000115)*(t**.94)
    az=a+.098*t*sin(.392*i)+.039*t*t*cos(.53*i)
    dz=(.00041+.00039*cos(.62*i))*t+.000481*sin(pi*t)-.00029*t*t
    return np.array((r*cos(az),r*sin(az),z+dz))

def fibres():
    Q=np.linspace(0.,1.,15)
    V,F,U=path_yarns([np.asarray([bristle(i,t) for t in Q]) for i in range(N)],
         [.000048+.000021*(.5+.5*cos(i*.671)) for i in range(N)],
         [(-sin(seeds(i)[1]),cos(seeds(i)[1]),0.) for i in range(N)],8)
    return V,F,U

def spec():
    return {ID+" "+n:d for n,d in ((BARREL,2),(CAP,2),(MALE,2),(FEMALE,2),(WIPER,0),(COLLAR,0),
            (STEM,2),(W1,2),(W2,2),(FIBRE,2*N))}

MOVING=(CAP,FEMALE,STEM,W1,W2,FIBRE)
def parts():
    for n,g,k,d in ((BARREL,barrel,"barrel",2),(CAP,cap,"cap",2),(MALE,lambda:screw(False),"barrel",2),
                    (FEMALE,lambda:screw(True),"neutral",2),(WIPER,wiper,"wiper",0),(COLLAR,shoulder,"metal",0),
                    (STEM,stem,"wand",2),(W1,lambda:wire(0),"metal",2),(W2,lambda:wire(1),"metal",2),
                    (FIBRE,fibres,"hair",2*N)):
        yield ID+" "+n,g(),k,d

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1280,dtype=np.float32)[None,:];v=np.linspace(0.,1.,584,dtype=np.float32)[:,None]
    a=.573+.034*np.sin(2*pi*(127*u+55*v))+.025*np.cos(2*pi*(217*u-184*v))+.019*np.sin(2*pi*(288*u+112*v))
    b=.415+.038*np.sin(2*pi*(2.11*u+188*v))+.033*np.cos(2*pi*(14.31*u-230*v))
    A=image_from_values(ID+" satin softly drawn packaging finish",a,T/"case-satin-rough.png","Non-Color")
    B=image_from_values(ID+" brushed alloy collar microfacet",b,T/"fine-alloy-rough.png","Non-Color")
    for k,n,c,r,x,m in (
        ("barrel","deep warm mulberry satin package barrel",(.178,.073,.068),.57,A,.016),
        ("cap","quiet reddish earth molded cap with ribs",(.325,.151,.096),.55,A,.012),
        ("neutral","internal warm dark closure liner",(.101,.075,.066),.62,None,.005),
        ("wiper","deep graphite plum flexible-look metering insert",(.049,.035,.039),.66,None,.007),
        ("metal","satin warm brushed champagne collar and core wire",(.370,.256,.178),.43,B,.78),
        ("wand","soft charcoal brown narrow stem",(.075,.064,.056),.53,A,.028),
        ("hair","deep clean chocolate sable nylon-look spool bristles",(.101,.060,.038),.574,A,.006)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.268 if k=="metal" else .233
        if k=="hair":p.inputs["Sheen Weight"].default_value=.24
        if x:
            j=w.nodes.new("ShaderNodeTexImage");j.image=x;w.links.new(j.outputs["Color"],p.inputs["Roughness"])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H373 spool axial and casing skin UV")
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

def moving_tree(o,a=0.,z=0.,r=1.):
    c=cos(a);s=sin(a);V=[]
    for v in o.data.vertices:
        x,y,h=o.matrix_world@v.co
        V.append((r*(x*c-y*s),r*(x*s+y*c),h+z))
    return BVHTree.FromPolygons(V,[tuple(p.vertices) for p in o.data.polygons])

def assess(A,move):
    B=get(A,BARREL);C=get(A,CAP);M=get(A,MALE);F=get(A,FEMALE)
    W=get(A,WIPER);X=get(A,COLLAR);D=get(A,STEM);Q=get(A,W1);T=get(A,W2);H=get(A,FIBRE)
    for a,b,n in ((B,M,"male neck anchored"),(C,F,"female thread anchored"),(B,X,"laid shoulder marker"),
         (B,W,"wiper fitted"),(C,D,"wand shoulder anchored"),(Q,D,"continuous wire A in wand"),
         (T,D,"continuous wire B in wand")):
        if not a.overlap(b):raise ValueError(f"missing real mechanical contact {n}")
    check=0;span=[]
    for rr in (.0009,.00197,.00215,.002286):
        for a in np.linspace(0.,2*pi,40,endpoint=False):
            x=rr*cos(a);y=rr*sin(a)
            if W.ray_cast((x,y,.087),(0.,0.,-1.),.020)[0] is not None:raise ValueError("modeled mascara opening is false/blocked")
            p=B.ray_cast((x,y,.090),(0.,0.,-1.),.088)[0]
            if p is None or not .0040<p[2]<.0048:raise ValueError(f"closed/solid reservoir instead of deep cavity {rr,a,p}")
            check+=1
    for a in np.linspace(0.,2*pi,64,endpoint=False):
        d=(cos(a),sin(a),0.)
        q=W.ray_cast((0.,0.,.07741),d,.006)[0]
        p=D.ray_cast((0.,0.,.07741),d,.006)[0]
        if q is None or p is None:raise ValueError("incomplete wiping ring around actual stem")
        g=(np.linalg.norm(q[:2])-np.linalg.norm(p[:2]))*1e3
        if not .46<g<.63:raise ValueError(f"unexpected measured wiping throat around stem {a,g}")
        span.append(float(g))
    threaded=[]
    for k in range(21):
        a=k*pi/2;h=PITCH*a/(2*pi)
        ff=move(FEMALE,a,h,1.);cc=move(CAP,a,h,1.)
        if any(c.overlap(x) for c in (ff,cc) for x in (B,M,W)):
            raise ValueError(f"true closure thread collision on synchronized screw phase {k}")
        threaded.append((k*90,h*1e3))
    # Free bristle geometry is deliberately too wide for the actual aperture.
    # A separate radius-scaled dry envelope is only a conservative passage
    # witness, never fabricated into an elastic material claim or output.
    folds=[];contact=0;rigid=0
    for z in (0.,.012,.021,.030,.036,.039,.042,.045,.048,.051,.054,.057,.060,.063,.066,.070,.076,.081):
        if any(move(n,0.,z,1.).overlap(W) or move(n,0.,z,1.).overlap(B) for n in (W1,W2,STEM)):
            raise ValueError(f"rigid wand or core cannot travel through actual fitted aperture {z}")
        rigid+=1
        free=move(FIBRE,0.,z,1.)
        if W.overlap(free):contact+=1
        bent=move(FIBRE,0.,z,.445)
        if W.overlap(bent) or B.overlap(bent):raise ValueError(f"scaled dry bristle envelope has no actual passage {z}")
        folds.append(z*1e3)
    if contact<8:raise ValueError("free spoolie wouldn't engage the credible narrow wiping throat")
    rr=[];ends=[]
    for i in range(0,N,7):
        a=bristle(i,0.);b=bristle(i,1.)
        u=H.find_nearest(a)[3];v=H.find_nearest(b)[3]
        z=min(Q.find_nearest(a)[3],T.find_nearest(a)[3])
        if u is None or v is None or not z<.00037 or u>.000079 or v>.000086:
            raise ValueError(f"wire-held bristle endpoints not found in actual meshes {i,u,v,z}")
        rr.append(float(z)*1e3);ends.append(float(np.linalg.norm(b[:2]))*1e3)
    return {"bottle_true_axial_bore_and_bottom_probes":check,"actual_wiper_stem_clearance_points":len(span),
            "radial_gap_between_stem_and_wiper_mm":[min(span),max(span)],
            "independently_stepped_dry_screw_poses":threaded,"rigid_spindle_passage_poses":rigid,
            "deliberate_free_spoolie_envelope_wiper_interference_poses":contact,
            "fictional_dry_compressed_envelope_valid_positions_mm":folds,"individually_modeled_wire_held_spoolie_strands":N,
            "actual_both_bristle_endpoints_probed":len(ends)*2,"actual_core_surface_distance_mm":[min(rr),max(rr)],
            "actual_sample_spoolie_tip_radial_range_mm":[min(ends),max(ends)]}

def audit(out,fmt):
    sc,OB=load(out,fmt);target=spec()
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid closed reservoir/brush component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)))
    dm=np.ptp(A,axis=0)*1e3
    if not (20.8<dm[0]<22.4 and 20.8<dm[1]<22.4 and 111.93<dm[2]<114.8):
        raise ValueError(f"unexpected main closed mascara tube bounds {dm}")
    q=assess({n:tree(o) for n,o in OB.items()},lambda n,a,z,r:moving_tree(get(OB,n),a,z,r))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<2 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent tube/wand parts or portable finish textures missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"closed_tube_bounds_mm":np.round(dm,6).tolist(),
            **q,"scope":"dry geometry only; compressed radial envelope is not flexible simulation, wiper force test, pigment or eye application claim"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Independent cosmetic mascara prop: hollow charge reservoir, genuine metering throat, cap with matched thread, and removable twisted core applicator. No wet formulation or test."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view in ("hero","spool"):
        trans=Matrix.Translation((.003,-.034,.01102))@Matrix.Rotation(pi/2.,4,"Y")
        for n in MOVING:
            o=get(OB,n)
            o.matrix_world=trans@o.matrix_world
    elif view=="wiper":
        for n in MOVING:get(OB,n).hide_render=True
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    stage(OB,view)
    floor.location.z=.00080
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.095,.066,.048,1.);p.inputs["Roughness"].default_value=.902
    p.inputs["Specular IOR Level"].default_value=.175
    V={"hero":((.136,-.192,.152),(.042,-.010,.035),.158,.78,-1.72,.108),
       "spool":((.052,-.079,.055),(.0339,-.034,.0115),.048,.82,-1.72,.038),
       "wiper":((.039,-.070,.163),(.001,0.,.075),.049,.84,-1.59,.044),
       "closed":((.040,-.127,.115),(.000,0.,.056),.143,1.15,-1.74,.091)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.167;k.inputs["Color"].default_value=(.250,.211,.174,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.06,-.59,.87) if view!="spool" else (-1.10,-.69,.46)
            l.data.energy=1130*side;l.data.size=.98*s0;l.data.size_y=.40*s0;l.data.color=(1.,.898,.815)
        elif l.location.y>0:
            o=(.71,.92,.98);l.data.energy=995*side;l.data.size=.86*s0;l.data.size_y=.42*s0;l.data.color=(.883,.934,1.)
        else:
            o=(1.18,-.87,.43);l.data.energy=421*side;l.data.size=.93*s0;l.data.size_y=.37*s0;l.data.color=(1.,.936,.861)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","spool","wiper","closed"),default="hero")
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
