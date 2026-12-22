"""H350 independent three-spare-roll canister with lift-out tray.

Joseph Joseph EasyStore and Brabantia ReNew were used for product-type
photographs only. The body, wood lid and retrieval fittings are original.
Existing local A159 paper geometry, not its dispenser, is only a compatibility
witness and temporary render context. No actual capacity outside that model,
protection, mold/water or performance claims. Nothing changes in A159.
"""
from pathlib import Path
from math import cos,sin,pi,exp
from functools import lru_cache
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H350"
N=212
M={}
CX=-.0075
CY=.0105
ROLLS=(.0254,.1310,.2366)
ROLL_CORE="卷纸_螺旋复合牛皮纸内芯"
ROLL_PAPER="卷纸_连续双层压花纸卷与垂尾"
UP=.142
TOP=.3515

def step(q):
    x=max(0.,min(1.,float(q)));return x*x*(3.-2.*x)

def around(n,c=True):
    return [(a,(a+1)%n) for a in range(n if c else n-1)]

def circle(r,z,a):
    return r*cos(a),r*sin(a),z

def rings(P,n=N,solid=False,fn=None,planar=False):
    v=[];f=[];uv=[]
    for z,r in P:
        v.extend((circle(r,z,i*2*pi/n) if fn is None else fn(r,z,i*2*pi/n)) for i in range(n))
    ns=len(P)
    for a,b in around(ns,not solid):
        for i,j in around(n):
            f.append((a*n+i,a*n+j,b*n+j,b*n+i))
            if planar:uv.append(tuple((.5+v[k][0]/.166,.5+v[k][1]/.166) for k in f[-1]))
            else:uv.append(((i/n,a/ns),((i+1)/n,a/ns),((i+1)/n,(a+1)/ns),(i/n,(a+1)/ns)))
    if solid:
        for a in (0,ns-1):
            # End-cap center follows the same height convention as the ring.
            c=tuple(np.asarray(v[a*n:(a+1)*n]).mean(0));b=len(v);v.append(c)
            for i,j in around(n):
                f.append((a*n+i,a*n+j,b))
                if planar:uv.append(tuple((.5+v[k][0]/.166,.5+v[k][1]/.166) for k in f[-1]))
                else:uv.append(((.5+.47*cos(i*2*pi/n),.5+.47*sin(i*2*pi/n)),(.5+.47*cos(j*2*pi/n),.5+.47*sin(j*2*pi/n)),(.5,.5)))
    return v,f,uv,[0]*len(f)

def vessel():
    p=[(.0105,.016),(.01055,.045),(.01090,.0618),(.01166,.0698),(.01275,.0734),(.0143,.0752),
       (.0200,.0766),(.0270,.0772)]
    p.extend((float(x),.07765-.0012*step((x-.280)/.051)+.00072*sin(2*pi*(x-.024)/.616)**2) for x in np.linspace(.032,.336,117))
    p.extend(((.3395,.07656),(.3457,.07635),(.3496,.07606),(.35122,.07567),(TOP,.07513),
       (TOP,.07234),(.35125,.07149),(.35034,.07083),(.347,.07047),(.336,.07035),
       (.291,.07038),(.227,.07048),(.115,.07052),(.050,.07057),(.032,.07059),(.0256,.07068),
       (.0235,.06999),(.0222,.06860),(.0211,.0641),(.02065,.0470),(.02065,.0140)))
    def wav(r,z,a):
        q=step((z-.018)/.037)*step((.336-z)/.033)*step((r-.071)/.0066)
        c=(.5+.5*cos(41*a+.07*sin(27*z)))**2
        return circle(r+q*(.00122*c-.00021),z,a)
    return rings(p,n=328,solid=True,fn=wav)

def wood():
    p=[(.35128,.006),(.35128,.041),(.35128,.0653),(.35130,.07355),(.35142,.0773),
       (.35210,.0782),(.35382,.07875),(.35713,.07870),(.36039,.07799),(.36179,.07672)]
    p.extend((.36248+.00082*step((.074-r)/.067),float(r)) for r in np.linspace(.0759,.0025,75))
    def shape(r,z,a):
        x,y,z=circle(r,z,a)
        o=max(0.,1.-(x/.033)**2-((y+.0435)/.0208)**2)
        q=-.00496*o**2.3*step((z-.35785)/.0038)
        return x,y,z+q
    return rings(p,solid=True,fn=shape,planar=True)

def pilot():
    return rings(((.3430,.0609),(.34305,.06728),(.34355,.06839),(.34466,.06912),
       (.3485,.06939),(.35090,.06942),(.35219,.06883),(.35252,.06605),
       (.35268,.0621),(.35021,.06103),(.34740,.06061),(.34458,.06055)))

def foot():
    p=((.00037,.05819),(.00021,.06061),(.00021,.0668),(.00046,.06837),(.00195,.06971),
       (.0042,.07034),(.00714,.07073),(.01053,.07131),(.01279,.07115),(.01378,.0704),
       (.01378,.06085),(.01261,.05955),(.00747,.05822))
    def shape(r,z,a):
        w=.00041*cos(18*a+.26)*step((z-.0012)/.0029)*step((.012-z)/.002)*step((r-.066)/.004)
        return circle(r+w,z,a)
    return rings(p,fn=shape)

def tray():
    p=((.02123,.0152),(.02123,.0432),(.02149,.0617),(.0224,.06592),(.0231,.06736),
       (.02345,.06792),(.02383,.0680),(.02412,.06755),(.0244,.0663),(.02455,.0623),
       (.02468,.03871),(.02505,.02141),(.02507,.01310),(.02527,.0091),(.0252,.00490))
    return rings(p,solid=True)

def stem():
    return rings(((.02173,.0023),(.02173,.00557),(.02203,.00704),(.02302,.00725),
          (.02492,.00668),(.02641,.00511),(.02916,.0048),(.0783,.00465),(.1534,.00465),
          (.26013,.00465),(.31892,.00465),(.32166,.00490),(.32207,.00564),
          (.32483,.00574),(.3274,.00518),(.32842,.00381)),n=100,solid=True)

def loop():
    V=[];F=[];UV=[]
    a0=.00642;b0=.00898;z0=.3308;n=72;m=28
    for a in np.linspace(0,2*pi,n,endpoint=False):
        s=np.array([cos(a)/a0,0.,sin(a)/b0]);s/=np.linalg.norm(s)
        k=np.array((a0*cos(a),-.00045,z0+b0*sin(a)));r=.00119
        for i in range(m):
            p=i*2*pi/m
            V.append(tuple(k+r*(cos(p)*s+np.array((0.,1.,0.))*sin(p))))
    for i,j in around(n):
        for a,b in around(m):
            F.append((i*m+a,i*m+b,j*m+b,j*m+a))
            UV.append(((i/n,a/m),(i/n,(a+1)/m),((i+1)/n,(a+1)/m),((i+1)/n,a/m)))
    return V,F,UV,[0]*len(F)

def parts():
    return [(ID+" shaded fluted closed base reserve vessel",vessel(),("verde",)),
            (ID+" oiled pale ash relief lid",wood(),("wood",)),
            (ID+" floating underlid pilot guide",pilot(),("back",)),
            (ID+" quiet cinnamon floor foot ring",foot(),("back",)),
            (ID+" lift-in storage stack tray",tray(),("push",)),
            (ID+" centre metal retrieval stem",stem(),("metal",)),
            (ID+" open ovoid retrieval loop",loop(),("metal",))]

def path159(out):
    return out.parents[2]/"A159"/"A159.glb"

@lru_cache(maxsize=3)
def a159_data(p):
    with p.open("rb") as f:
        magic,v,n,k,typ=struct.unpack("<4sIIII",f.read(20))
        if magic!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("official project A159 local GLB invalid")
        d=json.loads(f.read(k))
        k,n=struct.unpack("<II",f.read(8))
        if n!=0x004e4942:raise ValueError("A159 binary block missing")
        data=f.read(k)
    roll={}
    for no in d["nodes"]:
        name=no.get("name","")
        if name not in (ROLL_CORE,ROLL_PAPER):continue
        if any(a in no for a in ("rotation","scale","matrix")):
            raise ValueError("A159 source transform changed; inspect exact reference before reusing")
        P=[]
        for m in d["meshes"][no["mesh"]]["primitives"]:
            a=d["accessors"][m["attributes"]["POSITION"]];k=d["bufferViews"][a["bufferView"]]
            if a["componentType"]!=5126 or a["type"]!="VEC3" or k.get("byteStride",12)!=12:
                raise ValueError("A159 source exact positions unavailable")
            j=a.get("byteOffset",0)+k.get("byteOffset",0)
            g=np.frombuffer(data,dtype="<f4",offset=j,count=a["count"]*3).reshape(-1,3).astype("f8")
            g+=no.get("translation",(0.,0.,0.))
            v=np.column_stack((CX-g[:,1],CY-g[:,2],g[:,0]))
            P.append(v)
        roll[name]=np.concatenate(P)
    if len(roll)!=2:raise ValueError("missing A159 reference paper/core, no reproduction provided")
    return roll

def shade(k,n,c,r,m):
    x=bpy.data.materials.new(ID+" "+n);x.use_nodes=True;x.diffuse_color=(*c,1.)
    p=x.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=x.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.34
    M[k]=x;return x

def materials(out):
    shade("verde","earthy green powdered ribbed vessel",(.165,.225,.158),.565,.22)
    shade("wood","oiled ash with broad subtle millwork",(.428,.282,.161),.50,.0)
    shade("back","smoked cinnamon elastomer seat",(.126,.071,.047),.702,.0)
    shade("push","toasted clay inner rest disk",(.251,.135,.085),.66,.04)
    shade("metal","understated brown bronze retrieval eye",(.301,.186,.105),.427,.71)
    U=np.linspace(0,1,1536,dtype=np.float32)[None,:];V=U.T
    phase=2*pi*(33*V+1.93*U+1.06*np.sin(2*pi*(1.43*U+.33*V))+.42*np.sin(2*pi*U))
    veins=(.51+.49*np.sin(phase))**8
    noise=.017*np.cos(2*pi*(125*U+212*V))*np.sin(2*pi*(218*U-187*V))
    wide=.022*np.sin(2*pi*(2.0*U+4.2*V))+.019*np.cos(2*pi*(17*V+U))
    rgb=np.dstack((.758-.114*veins+noise+wide,.648-.093*veins+noise+wide*.95,.511-.067*veins+noise+wide*.75))
    rough1=.55+.023*np.cos(2*pi*(359*U+378*V))+.031*np.sin(2*pi*(283*U-493*V))
    rough2=.515+.072*veins+.038*np.sin(2*pi*(197*V+3*U))+.017*np.sin(phase)
    T=out/"textures";T.mkdir()
    a=image_from_values(ID+" mineral molded matte roughness",rough1,T/"olive-mineral-matte.png","Non-Color")
    b=image_from_values(ID+" ash wood upper profile",rgb,T/"oiled-ash-grain.png","sRGB")
    c=image_from_values(ID+" ash grain quiet directional roughness",rough2,T/"oiled-ash-roughness.png","Non-Color")
    for k,m in M.items():
        n=m.node_tree;i=n.nodes.new("ShaderNodeTexImage");i.image=c if k=="wood" else a
        n.links.new(i.outputs["Color"],n.nodes["Principled BSDF"].inputs["Roughness"])
        if k=="wood":
            i=n.nodes.new("ShaderNodeTexImage");i.image=b
            n.links.new(i.outputs["Color"],n.nodes["Principled BSDF"].inputs["Base Color"])

def mesh(n,g,k):
    v,f,uv,s=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Fired relief and ash endgrain UV")
    for a in k:d.materials.append(M[a])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=s[j]
        for i,q in zip(p.loop_indices,uv[j]):L.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update();sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=7:raise ValueError("only the seven original editable canister parts may be exported")
    nv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not a.is_manifold for a in b.edges) or any(f.calc_area()<1e-15 for f in b.faces):
            raise ValueError("invalid solid cup, foot, or pull loop "+n)
        c=len(b.verts)-len(b.edges)+len(b.faces)
        goal=0 if any(k in n for k in ("loop","foot ring","pilot guide")) else 2
        if c!=goal or not o.data.uv_layers.active:raise ValueError(f"missing UV or through opening {n,c}")
        nv+=len(b.verts);b.free()
    v=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(v,axis=0)*1e3
    if not (156.<dm[0]<161. and 156.<dm[1]<161. and 362.<dm[2]<366.):
        raise ValueError(f"unexpected reserve canister dims {dm}")
    f=lambda s:next(o for n,o in O.items() if s in n)
    A=tree(f("reserve vessel"));C=tree(f("ash relief"));G=tree(f("pilot guide"));B=tree(f("floor foot"))
    T=tree(f("stack tray"));S=tree(f("retrieval stem"));L=tree(f("retrieval loop"))
    if not (A.overlap(B) and C.overlap(G) and T.overlap(S) and L.overlap(S)):
        raise ValueError(f"pad, lid insert, lift tray or eye has disconnected from shell {tuple(bool(k) for k in (A.overlap(B),C.overlap(G),T.overlap(S),L.overlap(S)))}")
    if G.overlap(A) or L.overlap(G) or T.overlap(A) or G.overlap(S) or L.overlap(C):
        raise ValueError(f"canister free seating, nesting or lift path blocked: {tuple(bool(k) for k in (G.overlap(A),L.overlap(G),T.overlap(A),G.overlap(S),L.overlap(C)))}")
    bottom=[]
    for x in (-.038,-.018,0.,.018,.038):
        for y in (-.031,-.015,0.,.015,.031):
            q=A.ray_cast((x,y,.377),(0.,0.,-1.),.38)[0]
            r=A.ray_cast((x,y,-.003),(0.,0.,1.),.072)[0]
            if q is None or r is None or not .019<q[2]<.023 or not .0082<q[2]-r[2]<.0125:
                raise ValueError("actual closed base is not a genuinely deep continuous cavity")
            bottom.append((q[2]-r[2])*1000)
    diffs=[]
    for x in (-.018,-.008,0.,.008,.018):
        q=C.ray_cast((x,-.0435,.389),(0.,0.,-1.),.047)[0]
        u=C.ray_cast((x,.042,.389),(0.,0.,-1.),.047)[0]
        if q is None or u is None or not .0016<u[2]-q[2]<.0054:raise ValueError("actual carved lift relief absent")
        diffs.append((u[2]-q[2])*1000)
    for dx in (-.0029,0.,.0029):
        for z in (.3274,.3296,.332,.3345):
            if L.ray_cast((dx,-.015,z),(0.,1.,0.),.030)[0] is not None:
                raise ValueError("retrieval finger opening became closed")
    for h in (.0,.008,.026,.055,.104,.167):
        for tag in ("stack tray","retrieval stem","retrieval loop"):
            o=f(tag)
            t=Matrix.Translation((0.,0.,h))
            if tree(o,t@o.matrix_world).overlap(A):raise ValueError("tray lift strikes fluted canister before virtual travel")
        for tag in ("ash relief","pilot guide"):
            o=f(tag);t=Matrix.Translation((0.,0.,h))
            if h>0. and tree(o,t@o.matrix_world).overlap(A):raise ValueError("loose lid lift strikes outside shell")
    r0=a159_data(path159(out))
    U=np.concatenate(list(r0.values()))
    low=float(U[:,2].min());hi=float(U[:,2].max());t=hi-low
    measured=np.linalg.norm(U[:,:2],axis=1);largest=float(measured.max())
    occupieds=tuple((j,j+t) for j in ROLLS)
    for a,b in zip(occupieds,occupieds[1:]):
        if b[0]-a[1]<.00038:raise ValueError("actual A159 spare paper envelopes overlap")
    assert low<-.051 and hi>.051
    ab=[]
    for z in (.0255,.031,.046,.093,.178,.256,.303,.329,.3442,.3495,.35144):
        for k in range(144):
            a=k*2*pi/144
            d=(cos(a),sin(a),0.)
            q=A.ray_cast((0.,0.,z),d,.089)[0]
            if q is None:raise ValueError("unexpected magazine gap in a closed dry cylinder")
            t0=(q[0]*d[0]+q[1]*d[1])-largest
            if not .0021<t0<.0058:raise ValueError(f"reference paper and tail do not pass storage interior {z,k,t0}")
            ab.append(t0*1000)
    top=occupieds[-1][1]
    rg=r0[ROLL_CORE]
    inner=float(np.linalg.norm(rg[:,:2]-[CX,CY],axis=1).min())
    pinrad=max(float(np.linalg.norm(np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])[:,:2],axis=1).max()) for o in (f("retrieval stem"),f("retrieval loop")))
    coregap=inner-(float(np.linalg.norm((CX,CY)))+pinrad)
    if not .00024<coregap<.0055:raise ValueError("existing A159 core ID doesn't clear the independent riser")
    lids=[]
    for k in range(24):
        a=2*pi*k/24
        x=.0651*cos(a);y=.0651*sin(a)
        q=G.ray_cast((x,y,top-.001),(0.,0.,1.),.028)[0]
        if q is None or not .00099<q[2]-top<.0068:
            raise ValueError("three actual roll thicknesses do not clear the closed lid skirt")
        lids.append((q[2]-top)*1000)
    q=T.ray_cast((.034,.008,.041),(0.,0.,-1.),.024)[0]
    if q is None or not .0003<ROLLS[0]-q[2]<.0013:
        raise ValueError("the real spare stack does not rest near the storage tray")
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f0:
            m,v,n,k,h=struct.unpack("<4sIIII",f0.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("its standalone hardware GLB invalid")
            doc=json.loads(f0.read(k))
        a=doc.get("images",[])
        if len(a)!=3 or any("bufferView" not in q for q in a):raise ValueError("wood grain RGB and roughness maps are not embedded")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),actual_components=len(O),welded_vertices=nv,
        deep_base_thickness_range_mm=[round(min(bottom),4),round(max(bottom),4)],actual_blind_thumb_scoop_depth_mm=[round(min(diffs),4),round(max(diffs),4)],
        unobstructed_riser_grip_rays=12,empty_lid_and_stack_tray_positions_clear=6,
        distinct_real_A159_rolls_checked=3,actual_reference_geometry_vertices=len(U),
        product_radial_reference_envelope_witnesses=len(ab),minimum_exact_original_paper_radial_clearance_mm=round(min(ab),4),
        minimum_conservative_A159_core_to_riser_clearance_mm=round(coregap*1e3,4),
        paper_width_mm=round((hi-low)*1e3,4),upper_identical_A159_stack_face_mm=round(top*1e3,4),minimum_raised_inner_lid_clearance_mm=round(min(lids),4),
        reference_paper_tail_not_trimmed_or_exported=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*q) for q in parts()]
    O[0]["scope"]="Independent lidded dry canister, designed around a project A159 reference stack of three rolls, not the old single-roll holder. Paper and staging do not ship. No actual product performance claims."
    O[0]["refs"]="Public Joseph Joseph EasyStore and Brabantia ReNew type photographs. Original fluting, lid relief, pull-out riser and color."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(d),flush=True)

def paper_study(out,sc,lift):
    b=set(sc.objects);p=path159(out)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True);bpy.context.view_layer.update()
    new=[o for o in sc.objects if o not in b]
    s=[q for q in new if q.type=="MESH" and q.name in (ROLL_CORE,ROLL_PAPER)]
    if len(s)!=2:raise ValueError("local A159 staged paper/core names not matched")
    W={o.name:o.matrix_world.copy() for o in s}
    for q in new:
        if q not in s:bpy.data.objects.remove(q,do_unlink=True)
    z0=float(a159_data(p)[ROLL_PAPER][:,2].min())
    for o in s:
        name=o.name
        for i,z in enumerate(ROLLS):
            clone=o if i==0 else o.copy()
            if i:sc.collection.objects.link(clone)
            clone.name=f"Temporary A159 stock roll {i+1} "+("core" if name==ROLL_CORE else "paper")
            q=Matrix.Translation((CX,CY,z-z0+lift))@Matrix.Rotation(-pi/2,4,"Y")@W[name]
            clone.matrix_world=q
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    png=out/f"{fmt}-{view}-{px}.png"
    if png.exists():raise FileExistsError(png)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    q=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.103,.080,.069,1.);q.inputs["Roughness"].default_value=.907
    q.inputs["Specular IOR Level"].default_value=.20
    floor.location.z=0.
    if view=="detail":
        for n,o in O.items():
            if "ash relief" in n or "pilot guide" in n:o.location+=Vector((.061,.011,.040))
    if view=="stack":
        paper_study(out,sc,UP)
        for n,o in O.items():
            if any(s in n for s in ("stack tray","retrieval stem","retrieval loop")):
                o.location+=Vector((0.,0.,UP))
            elif "ash relief" in n or "pilot guide" in n:
                o.location+=Vector((.123,.093,-.339))
    views={"hero":((.485,-.801,.501),(0.,0.,.182),.459,.97),
           "detail":((.350,-.406,.572),(.033,.005,.349),.276,.84),
           "stack":((.517,-.831,.575),(.054,.027,.249),.571,.99)}
    P,A,S0,R=views[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.47,"detail":-1.67,"stack":-1.75}[view]
    w=sc.world.node_tree.nodes["Background"]
    w.inputs["Strength"].default_value=.18;w.inputs["Color"].default_value=(.261,.225,.193,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.357,-.395,.565);o.data.energy=74. if view!="detail" else 55.
            o.data.size=.346;o.data.size_y=.166;o.data.color=(1.,.909,.820)
        elif o.location.y>0:
            o.location=(.322,.273,.492);o.data.energy=49. if view!="detail" else 39.
            o.data.size=.287;o.data.size_y=.086;o.data.color=(.884,.948,1.)
        else:
            o.location=(.354,-.407,.205);o.data.energy=15.1
            o.data.size=.276;o.data.size_y=.111
        orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S0
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(png);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","stack"),default="hero")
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
