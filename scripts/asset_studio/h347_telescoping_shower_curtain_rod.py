"""H347 telescoping compression-end shower-curtain rod, independent hardware.

IKEA BOTAREN, Moen TR1000BN, and Umbra Chroma public photographs are type
references only. Original straight nested tubes, dual molded wall pads and
concealed coil. Geometric demo poses only; no spring force, load, wall
friction, waterproofness, mounting, standards or actual installation advice.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio
import h346_weighted_shower_curtain as curtain

ID="H347"
N=104
M={}
AXIS=(.0195,1.8928)
PX=.99972
STROKES=(-.139,-.097,-.050,0.,.049,.098)
INNER_START=.035
OUTER_END=.2478

def cycle(n,q=True):
    return [(i,(i+1)%n) for i in range(n if q else n-1)]

def ease(t):
    t=max(0.,min(1.,float(t)));return t*t*(3-2*t)

def lathe(profile,sign=1.,solid=False,n=N,relief=None):
    V=[];F=[];UV=[]
    for x,r in profile:
        for j in range(n):
            a=j*2*pi/n
            q=r+(relief(x,r,a) if relief else 0.)
            V.append((sign*x,q*cos(a),q*sin(a)))
    plen=len(profile)
    for i,k in cycle(plen,not solid):
        for j,q in cycle(n):
            F.append((i*n+j,i*n+q,k*n+q,k*n+j))
            UV.append(((i/plen,j/n),(i/plen,(j+1)/n),((i+1)/plen,(j+1)/n),((i+1)/plen,j/n)))
    if solid:
        for i in (0,plen-1):
            k=len(V);V.append((sign*profile[i][0],0.,0.))
            for j,q in cycle(n):
                F.append((i*n+j,i*n+q,k))
                UV.append(((.5+.46*cos(2*pi*j/n),.5+.46*sin(2*pi*j/n)),(.5+.46*cos(2*pi*q/n),.5+.46*sin(2*pi*q/n)),(.5,.5)))
    return V,F,UV,[0]*len(F)

def sleeve():
    def rib(x,r,a):
        g=ease((x-.219)/.011)*ease((.278-x)/.011)*ease((r-.014)/.002)
        return .00109*max(0.,cos(22*a+.2))**2.7*g
    return lathe(((.211,.01241),(.214,.01304),(.217,.01517),(.226,.01587),(.232,.01637),(.255,.01618),
        (.269,.01575),(.2745,.01495),(.2771,.01358),(.2780,.01242),(.2761,.01122),(.2701,.01117),
        (.2521,.01106),(.2479,.01192),(.2444,.01220),(.226,.01243),(.2138,.01253)),relief=rib)

def cup(s):
    p=((.9461,.01165 if s<0 else .00935),(.9475,.01294 if s<0 else .01078),(.9510,.0141),
       (.9601,.01552),(.9669,.01878),(.972,.0235),(.9753,.02695),(.9802,.02934),
       (.98584,.0301),(.9908,.02936),(.99170,.02843),(.99096,.02543),(.98779,.02437),
       (.9844,.0231),(.9782,.0189),(.9715,.01445),(.9625,.01203 if s<0 else .00995),
       (.9552,.01188 if s<0 else .0096))
    return lathe(p,s)

def pad(s):
    def ripple(x,r,a):
        p=ease((r-.0254)/.004)*ease((.9982-x)/.006)
        return .00057*p*cos(18*a+.2)
    return lathe(((.9869,.0128),(.9872,.0224),(.9881,.0249),(.9888,.02614),(.9901,.02643),
       (.9917,.02879),(.9931,.03090),(.9951,.03292),(.9978,.03327),(.99904,.03294),
       (.99972,.03213),(.99972,.02906),(.99919,.02844),(.99863,.02781),(.99863,.02652),(.99972,.0255),
       (.99972,.02265),(.99912,.02196),(.99848,.0212),(.99848,.02013),(.99972,.01925),
       (.99972,.0155),(.99909,.01517),(.99877,.01474),(.99877,.01347),(.99972,.01284),
       (.99972,.00635)),s,True,n=128,relief=ripple)

def coil():
    N0=278;n=22;V=[];F=[];UV=[]
    L=.0981;A=2*pi*8.45
    for i,t in enumerate(np.linspace(0.,1.,N0)):
        a=A*t;cx=-.9318+L*t;R=.00764-.00069*(ease((.023-t)/.021)+ease((t-.975)/.020))
        Y,Z=R*cos(a),R*sin(a)
        W=np.array((L,-A*R*sin(a),A*R*cos(a)));W/=np.linalg.norm(W)
        K=np.array((0.,cos(a),sin(a)));B=np.cross(W,K)
        for j in range(n):
            d=j*2*pi/n
            V.append(tuple(np.array((cx,Y,Z))+.00082*(cos(d)*K+sin(d)*B)))
    for i,k in cycle(N0,False):
        for j,q in cycle(n):
            F.append((i*n+j,i*n+q,k*n+q,k*n+j))
            UV.append(((j/n,i/N0),((j+1)/n,i/N0),((j+1)/n,k/N0),(j/n,k/N0)))
    for i in (0,N0-1):
        d=len(V);a=0. if i==0 else A
        V.append((-.9318+L*(i/(N0-1)),.00695*cos(a),.00695*sin(a)))
        for j,q in cycle(n):
            F.append((i*n+j,i*n+q,d))
            UV.append(((.5+.43*cos(2*pi*j/n),.5+.43*sin(2*pi*j/n)),(.5+.43*cos(2*pi*q/n),.5+.43*sin(2*pi*q/n)),(.5,.5)))
    return V,F,UV,[0]*len(F)

def parts():
    A=lathe(((-.9655,.01169),(-.9644,.01256),(-.9605,.01294),(-.947,.01294),(.112,.01294),
       (.2432,.01294),(.2474,.01292),(OUTER_END,.01248),(.2468,.01159),(.2442,.01119),(.221,.01119),
       (-.815,.01119),(-.951,.01119),(-.9622,.01118),(-.9652,.01144)))
    B=lathe(((INNER_START,.00957),(.0361,.01009),(.041,.01041),(.071,.01044),(.508,.01044),
       (.9344,.01044),(.9516,.01041),(.9567,.01011),(.9578,.00955),(.95655,.00897),(.9539,.00884),
       (.920,.00883),(.160,.00883),(.059,.00883),(.0377,.00887),(INNER_START,.00910)))
    C=lathe(((.207,.01077),(.2094,.01124),(.2138,.01155),(.2376,.01155),(.2449,.01165),(.2478,.01216),
       (.2503,.01218),(.2532,.01194),(.2542,.01091),(.2516,.01065),(.2442,.01062),(.211,.01063)))
    D=lathe(((.895,.0039),(.8972,.00517),(.9136,.0054),(.9285,.00548),(.9329,.00593),(.9334,.00829),
       (.9352,.00851),(.9365,.01032),(.9394,.01091),(.9459,.01099),(.9548,.0109),
       (.9625,.01048),(.9689,.01014),(.9786,.00972),(.9845,.00946),(.9896,.0094)),sign=-1.,solid=True)
    E=lathe(((.9331,.00564),(.9358,.00774),(.9371,.00911),(.9399,.00942),(.9481,.0111),(.9564,.01128),
       (.9639,.01124),(.9712,.01043),(.9783,.0100),(.9863,.01034),(.9898,.01017)),solid=True)
    G=lathe(((-.8329,.00455),(-.8329,.00916),(-.8314,.01081),(-.8296,.01152),(-.8247,.01152),
       (-.8227,.01017),(-.8228,.00513),(-.8239,.00455)))
    return [(ID+" left main hollow tube",A,("warm",)),
            (ID+" right floating inner tube",B,("nickel",)),
            (ID+" ribbed junction fore collar",sleeve(),("umber",)),
            (ID+" nested trim colored guide",C,("copper",)),
            (ID+" left moving pressure plunger",D,("nickel",)),
            (ID+" right terminal pin",E,("nickel",)),
            (ID+" left spun pressure cup",cup(-1.),("warm",)),
            (ID+" right spun pressure cup",cup(1.),("warm",)),
            (ID+" left recessed wall pad",pad(-1.),("sage",)),
            (ID+" right recessed wall pad",pad(1.),("sage",)),
            (ID+" internal helical compression coil",coil(),("coil",)),
            (ID+" coil socket stop ring",G,("copper",))]

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.34
    M[k]=t;return t

def materials(out):
    shade("warm","satin honey bronze thick tube",(.389,.219,.105),.422,.76)
    shade("nickel","toasted pewter thin slider",(.249,.214,.163),.431,.78)
    shade("umber","chestnut ring dry grip rib",(.183,.088,.046),.583,.30)
    shade("copper","quiet copper exposed guide reveal",(.287,.127,.066),.512,.60)
    shade("sage","charcoal thyme rubber",(.101,.136,.112),.708,.0)
    shade("coil","warm exposed spring flex illustration",(.319,.273,.219),.381,.76)
    T=out/"textures";T.mkdir()
    U=np.linspace(0.,1.,1280,dtype=np.float32)[None,:];V=U.T
    S=.419+.042*np.sin(2*pi*(2.7*U+437*V))+.023*np.cos(2*pi*(9.1*U+251*V))
    G=.680+.069*np.sin(2*pi*(219*U-219*V))*np.cos(2*pi*(217*U+373*V))+.034*np.sin(2*pi*(423*U-364*V))
    pa=image_from_values(ID+" directional satin brass roughness",S,T/"honey-brush-roughness.png","Non-Color")
    pb=image_from_values(ID+" lightly crowned end pad grain",G,T/"thyme-pad-roughness.png","Non-Color")
    for k in M:
        n=M[k].node_tree;i=n.nodes.new("ShaderNodeTexImage");i.image=pb if k in ("sage","umber") else pa
        n.links.new(i.outputs["Color"],n.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,k):
    V,F,U,I=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="Metal axial and wall pad disk map")
    for q in k:d.materials.append(M[q])
    for i,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=I[i]
        for j,q in zip(p.loop_indices,U[i]):L.data[j].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def raw(g):
    v,f,_,_0=g
    return BVHTree.FromPolygons(v,f)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def fixture(out,sc,hanging=False):
    root=out.parents[1]/"H346"
    for q in sorted(root.glob("r*"),reverse=True):
        p=q/"H346.glb"
        if not (p.is_file() and all((q/f"audit-{f}.json").is_file() for f in ("blend","glb"))):continue
        pre=set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
        O=[o for o in sc.objects if o not in pre and o.type=="MESH"]
        if len(O)!=35:raise ValueError("audited H346 GLB unexpectedly has different part count")
        for o in O:o.name="Temporary "+o.name
        bpy.context.view_layer.update()
        return O,"H346 "+q.name+" actual audited project GLB"
    if hanging:
        curtain.M.clear()
        curtain.shade("canvas","set dressing solid oatmeal curtain",(.346,.237,.157),.721,0.)
        curtain.shade("edge","set dressing chestnut garment edge",(.179,.116,.067),.741,0.)
        curtain.shade("lower","set dressing weighted hem",(.201,.095,.063),.73,0.)
        curtain.shade("thread","set dressing faded stitching",(.388,.279,.157),.78,0.)
        curtain.shade("weights","set dressing enclosed weights",(.103,.092,.082),.70,.0)
        curtain.shade("rustmetal","set dressing bronze eyelets",(.277,.186,.112),.37,.66)
        curtain.shade("darkmetal","set dressing aged hooks",(.126,.089,.059),.49,.63)
        A=[curtain.mesh("Temporary "+n,g,k) for n,g,k in curtain.parts()]
        bpy.context.view_layer.update()
        return A,"H346 exact procedural mesh (audited source GLB not available at render time)"
    return [],"H346 exact procedural mesh (audited source GLB not present for this build)"

def attach(out,sc,O,keep=False):
    Q,source=fixture(out,sc,keep)
    if Q:
        testing=[tree(o) for o in Q if "woven panel" in o.name or "hanging split ring" in o.name]
    else:
        testing=[raw(curtain.sheet())]+[raw(curtain.hook(x)) for x in curtain.EYEX]
    if len(testing)!=13:raise ValueError("expected textile and the twelve curtain rings")
    W=Matrix.Translation((0.,*AXIS))
    D=[tree(o,W@o.matrix_world) for o in O.values() if ("hollow tube" in o.name or "inner tube" in o.name or "junction" in o.name or "guide" in o.name)]
    if any(a.overlap(b) for a in D for b in testing):raise ValueError("true H346 curtain or ring surfaces cross the decorative telescoping rod")
    if keep:
        for o in O.values():o.matrix_world=W@o.matrix_world
    else:
        for o in Q:bpy.data.objects.remove(o,do_unlink=True)
    return dict(fixture=source,curtain_and_hardware_clear_mesh_pairs=len(D)*len(testing),not_real_installation=True)

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=12:raise ValueError("unexpected part count in independent rod export")
    welded=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError("not an editable closed rod component "+n)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        goal=2 if any(q in n for q in ("plunger","terminal","wall pad","helical")) else 0
        if chi!=goal or not o.data.uv_layers.active:raise ValueError(f"the actual tube, flange or cuff geometry/UV differs {n,chi,goal}")
        welded+=len(b.verts);b.free()
    xyz=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(xyz,axis=0)*1e3
    if not (1999.<dm[0]<2001. and 66.<dm[1]<68. and 66.<dm[2]<68. and xyz[:,0].max()<1.):
        raise ValueError(f"bad independent opening dimensions {dm}")
    get=lambda t:next(o for n,o in O.items() if t in n)
    A=tree(get("left main hollow tube"));B=tree(get("right floating inner tube"));S=tree(get("ribbed"))
    C=tree(get("trim colored"));P=tree(get("pressure plunger"));N=tree(get("terminal pin"))
    CL=tree(get("left spun"));CR=tree(get("right spun"))
    E=tree(get("helical"));G=tree(get("socket stop"))
    L=tree(get("left recessed"));R=tree(get("right recessed"))
    if A.overlap(B) or A.overlap(E) or E.overlap(P) or S.overlap(B) or C.overlap(B):
        raise ValueError(f"nominal spring or telescopic metal interferes {tuple(bool(x) for x in (A.overlap(B),A.overlap(E),E.overlap(P),S.overlap(B),C.overlap(B)))}")
    for a,b,label in ((A,C,"guide seating"),(A,S,"collar seating"),(A,CL,"left cup fit"),(B,N,"right terminal contact"),
                      (B,CR,"right cup fit"),(A,G,"socket seat"),(CL,L,"left end rubber edge"),(CR,R,"right end rubber edge")):
        if not a.overlap(b):raise ValueError("expected modeled joint absent: "+label)
    for o in (A,B):
        ax=-.961 if o is A else .040
        for a in np.linspace(0,2*pi,20,endpoint=False):
            if o.ray_cast((ax,.003*cos(a),.003*sin(a)),(1,0,0),.101)[0] is not None:
                raise ValueError("hollow telescoping lumen is blocked by closed disk")
    slides=0;gap=[];ro=[]
    for dx in STROKES:
        moving=get("right floating inner tube")
        W=Matrix.Translation((dx,0.,0.))@moving.matrix_world
        D=tree(moving,W)
        if any(D.overlap(q) for q in (A,S,C,P,G)):
            raise ValueError(f"telescoping overlap limited before virtual length pose {dx}")
        for x in (.176,.201,.230,.244):
            for a in np.linspace(0,2*pi,12,endpoint=False):
                o=(x,0.,0.);d=(0.,cos(a),sin(a))
                s=lambda p:p[1]*d[1]+p[2]*d[2]
                outer=D.ray_cast((x,.01057*d[1],.01057*d[2]),(0.,-d[1],-d[2]),.007)[0]
                toward=A.ray_cast(o,d,.028)[0]
                post=C.ray_cast(o,d,.028)[0]
                if outer is None or toward is None:raise ValueError("a telescoping ring section no longer has two coaxial walls")
                a0=min(s(toward),s(post)) if post is not None else s(toward)
                b=a0-s(outer)
                if not .00012<b<.00102:raise ValueError(f"unexpected measured wall gap {b}")
                gap.append(b*1e3)
        ro.append((OUTER_END-INNER_START-dx)*1000)
        slides+=1
    floors=0;grooves=[]
    for s,H in ((-1.,L),(1.,R)):
        for a in np.linspace(0,2*pi,24,endpoint=False):
            for r in (.0085,.017,.0236,.0301):
                q=H.ray_cast((s*1.002,r*cos(a),r*sin(a)),(-s,0,0),.012)[0]
                if q is None or not .99970<abs(q[0])<.99974:raise ValueError("wall pad contact lands not co-planar")
                floors+=1
            for r in (.01415,.02068,.02718):
                q=H.ray_cast((s*1.002,r*cos(a),r*sin(a)),(-s,0,0),.012)[0]
                if q is None or not .00077<PX-abs(q[0])<.00137:raise ValueError("true recessed tread band missing")
                grooves.append((PX-abs(q[0]))*1e3)
    turns=0
    for tt in np.linspace(.058,.947,27):
        a=2*pi*8.45*tt
        x=-.9318+.0981*tt;d=(0.,cos(a),sin(a))
        p=E.ray_cast((x,0.,0.),d,.011)[0]
        if p is None or not .0065<sqrt(p[1]**2+p[2]**2)<.00757:raise ValueError("missing real helical coil geometry")
        turns+=1
    fit=attach(out,sc,O)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            q,v,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if q!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("invalid GLB")
            d=json.loads(f.read(l))
        im=d.get("images",[])
        if len(im)!=2 or any("bufferView" not in a for a in im):raise ValueError("missing surface finish geometry texture")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),welded_vertices=welded,
        real_hollow_tube_lumen_rays=40,coaxial_digital_sliding_poses=slides,
        minimum_numeric_overlap_mm=round(min(ro),3),tube_to_guide_radial_gap_mm=[round(min(gap),4),round(max(gap),4)],
        wall_pad_contact_rays=floors,two_cap_recesses_checked=len(grooves),
        actual_end_groove_depth_mm=[round(min(grooves),4),round(max(grooves),4)],
        modeled_helical_radius_witnesses=turns,**fit)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Original independently editable wall-pad telescoping shower curtain rod model. No curtain, spring-force, slip, structural capacity or installation claims. H346 is a temporary visual reference only."
    O[0]["refs"]="IKEA BOTAREN, Moen TR1000BN and Umbra Chroma product photographs were used to establish product type. Source shape, finishes, and geometry original."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(d),flush=True)

def cube(n,p,d,c,rad):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=p);o=bpy.context.object;o.name="Temporary "+n;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(c);o.hide_select=True
    if rad:
        b=o.modifiers.new("Rounded cameo corners","BEVEL");b.width=rad;b.segments=3
    return o

def bathroom():
    g=shade("plaster","photography-only pressed almond tile color",(.195,.162,.142),.81,.0)
    h=shade("tile","photography-only old blush warm gloss tile",(.267,.222,.181),.57,.0)
    k=shade("wall","photography-only oat tile end wall",(.222,.191,.156),.69,.0)
    cube("plaster between tiles",(0.,.263,1.38),(2.25,.030,1.87),g,0.)
    for i in range(-4,5):
        for j in range(-3,4):
            x=.245*i+.123*(j%2);z=1.42+.205*j
            cube("background stone tile",(x,.237,z),(.242,.024,.2024),h,.0009)
    for s in (-1.,1.):
        cube("smooth photographed shower jamb",(s*1.076,-.062,1.335),(.152,.658,1.96),k,.007)
    cube("small shower curb",(0.,-.165,.040),(2.,.108,.078),k,.006)

def render(out,fmt,view,px,spp):
    p=out/f"{fmt}-{view}-{px}.png"
    if p.exists():raise FileExistsError(p)
    sc,O=load(out,fmt);cam=studio(sc)
    plain=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=plain.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.095,.073,.059,1.);m.inputs["Roughness"].default_value=.93
    m.inputs["Specular IOR Level"].default_value=.24
    plain.location.z=-.0362
    if view=="installed":
        result=attach(out,sc,O,True);print(json.dumps(result),flush=True);bathroom()
    elif view=="coupling":
        # Small non-mechanical rolled-out presentation of the whole shroud,
        # without editing or removing either metal nesting tube in the output.
        c=next(o for n,o in O.items() if "ribbed" in n);c.location+=Vector((.045,-.019,.047))
    elif view=="cap":
        # Temporary spring and pressure insert illustrate the end assembly.
        for n,o in O.items():
            if "left spun" in n:o.location+=Vector((-.117,-.012,.054))
            if "left recessed" in n:o.location+=Vector((-.149,-.007,.070))
            if "helical" in n:o.location+=Vector((-.028,-.003,.027))
            if "plunger" in n:o.location+=Vector((-.025,-.026,.040))
    V={"hero":((.475,-1.828,.439),(0.,.0,.007),2.28,.33),
       "coupling":((.400,-.268,.194),(.247,-.004,.021),.284,.67),
       "installed":((.784,-2.855,2.348),(.002,.020,1.470),2.42,.69),
       "cap":((-1.210,-.322,.331),(-.979,-.002,.018),.435,.71)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.61,"coupling":-1.76,"installed":-1.41,"cap":-1.65}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.21
    w.inputs["Color"].default_value=(.261,.226,.192,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            rel=(-.440,-.769,.593) if view in ("hero","installed") else (-.191,-.218,.198)
            o.data.energy=168. if view in ("hero","installed") else 18.3
            o.data.size=1.145 if view in ("hero","installed") else .261
            o.data.size_y=.243 if view in ("hero","installed") else .101
            o.data.color=(1.,.901,.781)
        elif o.location.y>0:
            rel=(.687,.084,.576) if view in ("hero","installed") else (.143,-.009,.111)
            o.data.energy=118. if view in ("hero","installed") else 10.2
            o.data.size=.847 if view in ("hero","installed") else .177
            o.data.size_y=.287 if view in ("hero","installed") else .087
            o.data.color=(.886,.948,1.)
        else:
            rel=(.711,-.843,.382) if view in ("hero","installed") else (.183,-.191,.119)
            o.data.energy=49. if view in ("hero","installed") else 5.3
            o.data.size=.633 if view in ("hero","installed") else .182
            o.data.size_y=.192 if view in ("hero","installed") else .101
        o.location=tuple(a+b for a,b in zip(A,rel));orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","coupling","installed","cap"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
