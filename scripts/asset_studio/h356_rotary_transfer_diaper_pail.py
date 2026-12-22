"""H356 nursery pail with a genuine double-sided rotary transfer drum.

Momcozy DP01 operating photos and L.A. Baby MAGIC DP-110 product renderings
establish this distinct category. Oat shell, juniper lid and torch-clay drum are
original. H356 has one blind carrying pocket (not a direct-open trash lid, a
film-wrapping system or an electrical appliance), two fixed supports, a manual
crank and a replaceable open liner collar. Digital mechanism evidence only;
no odor, leakage, safety, loading capacity or physical performance claim.
"""
from pathlib import Path
from math import sin,cos,sqrt,pi
import argparse,json,re,struct,sys
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H356"
ZC=.607
N=192
DRUM="rotary transfer blind pocket"
CROWN="fixed juniper transfer housing"
BODY="oat molded deep pail"
COLLAR="open removable liner collar"
FURN={"cream":("toasted oat molded polymer",(.323,.242,.162),.56,.04),
      "juniper":("smoked juniper head",(.131,.204,.148),.56,.03),
      "pocket":("burnt apricot receiving interior",(.257,.110,.059),.579,.023),
      "clay":("terra-cotta undulating drum",(.383,.184,.111),.493,.026),
      "char":("brown-charcoal elastomer",(.051,.046,.037),.731,.01),
      "creamline":("warm buff detent marking",(.462,.342,.222),.575,.012),
      "bronze":("champagne bronze axle collars",(.299,.208,.117),.439,.73)}
M={}

def smooth(t):
    q=max(0.,min(1.,t));return q*q*(3.-2.*q)

def cyc(n):
    return [(i,(i+1)%n) for i in range(n)]

def round_x(a,x,y,p):
    return (abs(cos(a)/x)**p+abs(sin(a)/y)**p)**(-1./p)

def loop(profile,fn,n=N,close=True):
    v=[fn(z,r,2*pi*t/n) for z,r in profile for t in range(n)]
    a=[];u=[];J=len(profile)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for k,l in cyc(n):
            a.append((i*n+k,i*n+l,j*n+l,j*n+k))
            u.append(((k/n,i/J),((k+1)/n,i/J),((k+1)/n,(i+1)/J),(k/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(v);v.append(tuple(np.mean(v[i*n:(i+1)*n],axis=0)))
            for j,k in cyc(n):
                a.append((i*n+j,i*n+k,c))
                u.append(tuple((.5+.467*cos(2*pi*t/n),.5+.467*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return v,a,u,[0]*len(a)

def shell():
    p=[(.008,.118),(.008,.146),(.0094,.153),(.0133,.158),(.0195,.163),
       (.034,.167),(.057,.168),(.092,.166),(.16,.164),(.28,.164),(.397,.162),
       (.458,.160),(.485,.160),(.501,.158),(.510,.156),(.513,.1537),
       (.5137,.1511),(.5115,.1488),(.504,.1479),(.478,.149),(.450,.150),
       (.380,.152),(.270,.154),(.160,.1535),(.069,.152),(.036,.148),(.026,.142),
       (.022,.127),(.022,.094)]
    def fun(z,r,a):
        g=smooth((z-.023)/.055)*(1.-smooth((z-.349)/.115))
        flute=.00073*g*(cos(80*a)+.18*cos(160*a))
        return (r+flute)*cos(a),(r+flute)*sin(a)*(.774+.018*smooth(z/.45)),z
    return loop(p,fun,n=640,close=False)

def sole():
    p=((.000,.1485),(.000,.1539),(.0012,.1568),(.0037,.1598),(.008,.1602),
       (.017,.1612),(.023,.1600),(.026,.1578),(.0268,.154),(.023,.1515),
       (.013,.149),(.009,.1466),(.002,.1466))
    return loop(p,lambda z,r,a:(r*cos(a),.784*r*sin(a),z),n=192)

def closed_rings(profile,fn,n=256):
    return loop(profile,fn,n=n,close=True)

def housing():
    p=((.506,.00),(.513,.00),(.530,.00),(.554,.00),(.589,.00),(.622,.00),(.649,.00),
       (.670,.00),(.686,.006),(.696,.010),(.702,.014),(.704,.019),(.704,.029),
       (.702,.048),(.699,.075),(.698,.100),(.698,.130),(.700,.148),
       (.697,.161),(.691,.168),(.679,.170),(.667,.171),(.648,.169),(.627,.168),
       (.600,.168),(.565,.166),(.540,.165),(.518,.163),(.508,.161),(.503,.159),
       (.503,.153),(.505,.140),(.506,.074),(.506,.036))
    def fun(z,d,a):
        # Conservative absolute clearance to a spinning rotor (not a glued-in lid).
        ry=max(.0751,sqrt(max(0.,.1069**2-(z-ZC)**2))+.0081+.0065*smooth((.692-z)/.051))
        rx=.1310
        ix=round_x(a,rx,ry,19.)
        ex=2.25+5.75*smooth((z-.507)/.052)*(1.-.40*smooth((z-.657)/.045))
        ox=round_x(a,max(.154,d),max(.127,d*.797),ex)
        u=min(1.,d/.161);r=ix*(1.-u)+ox*u
        return r*cos(a),r*sin(a),z
    return closed_rings(p,fun)

def lip():
    p=((.692,.00000),(.694,.00000),(.6985,.00035),(.7015,.0010),(.7046,.0027),
       (.7064,.0042),(.7065,.0061),(.7056,.0079),(.7043,.0094),
       (.7029,.0099),(.700,.0083),(.697,.0062),(.694,.0038),(.692,.0020))
    return closed_rings(p,lambda z,d,a:((round_x(a,.1251,.0728,15.)+d)*cos(a),
                                             (round_x(a,.1251,.0728,15.)+d)*sin(a),z))

def collar():
    p=((.482,.000),(.491,.000),(.501,.000),(.506,.001),(.5089,.0021),(.5096,.0048),
       (.5098,.0101),(.5086,.0174),(.5065,.0220),(.503,.0240),(.499,.0240),
       (.495,.0230),(.494,.020),(.498,.016),(.498,.013),(.492,.009),(.483,.006))
    return closed_rings(p,lambda z,d,a:((round_x(a,.132,.094,2.1)+d)*cos(a),
                                             (round_x(a,.132,.094,2.1)+d)*sin(a),z))

def drum():
    x=[-.1224,-.1217,-.1202,-.1172,-.1132]+list(np.linspace(-.106,.106,59))+[.1132,.1172,.1202,.1217,.1224]
    v=[];f=[];uv=[];m=[]
    for j in x:
        seam=smooth((abs(j)-.1126)/.0115)
        for k in range(N):
            a=(2*k/N-1.)*pi
            q=max(abs(j)/.106,abs(a)/(23*2*pi/N))
            rr=(.1038-.006*seam)-(.0760-.0041*cos(6*a))*smooth((1.-q)/.325)
            v.append((j,-rr*sin(a),ZC+rr*cos(a)))
    for i in range(len(x)-1):
        for k,l in cyc(N):
            f.append((i*N+k,(i+1)*N+k,(i+1)*N+l,i*N+l))
            uv.append(((k/N,i/(len(x)-1)),(k/N,(i+1)/(len(x)-1)),((k+1)/N,(i+1)/(len(x)-1)),((k+1)/N,i/(len(x)-1))))
            ag=(2*(k+.5)/N-1.)*pi
            q=max(abs((x[i]+x[i+1])/2)/.106,abs(ag)/(23*2*pi/N))
            m.append(int(q<.835))
    for i in (0,len(x)-1):
        c=len(v);v.append((x[i],0.,ZC))
        for k,l in cyc(N):
            f.append((i*N+k,i*N+l,c));m.append(0)
            uv.append(tuple((.5+.468*cos(2*pi*t/N),.5+.468*sin(2*pi*t/N)) for t in (k,l))+((.5,.5),))
    return v,f,uv,m

def along_x(p,s=1.,center=(0.,ZC),open=False,n=144,grip=0.):
    def fun(x,r,a):
        y,z=center
        rr=r+grip*cos(18*a)*smooth((r-.023)/.013)
        return s*x,y+rr*cos(a),z+rr*sin(a)
    return loop(p,fun,n=n,close=open)

def bearing(s):
    p=((.1245,.0117),(.1290,.0113),(.1586,.0113),(.162,.012),(.164,.0137),(.164,.024),
       (.1619,.0288),(.1550,.031),(.137,.031),(.129,.029),(.126,.026),(.1243,.023),(.1243,.016))
    return along_x(p,s,open=True)

def axle(s):
    p=((.112,.007),(.113,.0104),(.119,.01045),(.154,.01045),(.169,.0104),
       ((.190 if s>0 else .175),.0104),((.191 if s>0 else .176),.0082))
    return along_x(p,s)

def hub(s):
    p=((.172 if s>0 else .158,.011),(.168 if s>0 else .162,.017),
       (.169 if s>0 else .163,.027),(.174 if s>0 else .169,.030),(.181 if s>0 else .174,.030),
       (.186 if s>0 else .177,.027),(.188 if s>0 else .178,.021),(.188 if s>0 else .178,.009))
    return along_x(p,s,n=180,grip=.00044)

def arm():
    profile=((.178,.69),(.179,.88),(.181,.994),(.184,1.),(.199,1.),
             (.203,.969),(.205,.891),(.2065,.715),(.2065,.38))
    def fun(x,r,a):
        l=round_x(a,.0502,.0197,2.34);q=.0312
        return x,-q+l*r*cos(a),ZC+l*r*sin(a)
    return loop(profile,fun,n=192,close=False)

def grip():
    p=((.1865,.0129),(.1884,.0198),(.1911,.0250),(.1951,.0274),(.2041,.0274),(.209,.0261),
       (.213,.0232),(.2155,.0200),(.2177,.0157),(.218,.008))
    return along_x(p,center=(-.0695,ZC),n=180,grip=.00070)

def dot(x,y,k):
    p=((.7024,.0017),(.7026,.0028),(.703,.0030),(.7042,.0031),(.7051,.0029),(.7052,.0016))
    return loop(p,lambda z,r,a:(x+r*cos(a),y+r*sin(a),z+k),n=48,close=False)

def parts():
    return [("H356 "+BODY,shell(),["cream"],2),("H356 shadow base grip",sole(),["char"],0),
            ("H356 "+CROWN,housing(),["juniper"],0),("H356 fixed sealing lip",lip(),["char"],0),
            ("H356 "+COLLAR,collar(),["bronze"],0),("H356 "+DRUM,drum(),["clay","pocket"],2),
            ("H356 left stationary bearing",bearing(-1.),["bronze"],0),("H356 right stationary bearing",bearing(1.),["bronze"],0),
            ("H356 left spindle",axle(-1.),["char"],2),("H356 right spindle",axle(1.),["char"],2),
            ("H356 left end plug",hub(-1.),["juniper"],2),("H356 right drive hub",hub(1.),["clay"],2),
            ("H356 rotating crank arm",arm(),["clay"],2),("H356 rotating soft thumb cap",grip(),["char"],2),
            ("H356 brief ready mark near",dot(.121,-.082,-.0025),["creamline"],2),
            ("H356 brief ready mark far",dot(.131,-.094,-.0048),["creamline"],2)]

def materials(out):
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1024,dtype=np.float32)[None,:]; v=u.T
    wave=.541+.044*np.cos(2*pi*(196*u-182*v))*np.sin(2*pi*(149*u+311*v))+.030*np.sin(2*pi*(337*u+4.7*v))
    satin=.465+.039*np.sin(2*pi*(3.2*u+328*v))+.032*np.sin(2*pi*(142*u-233*v))
    A=image_from_values(ID+" warm polymer dry grain",wave,T/"dry-polymer-grain.png","Non-Color")
    B=image_from_values(ID+" anodized fold",satin,T/"rolled-metal-grain.png","Non-Color")
    for key,(n,c,r,m) in FURN.items():
        t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
        k=t.node_tree.nodes["Principled BSDF"];k.inputs["Base Color"].default_value=t.diffuse_color
        k.inputs["Roughness"].default_value=r;k.inputs["Metallic"].default_value=m
        k.inputs["Specular IOR Level"].default_value=.31
        if key not in ("char","creamline"):
            a=t.node_tree.nodes.new("ShaderNodeTexImage");a.image=B if key=="bronze" else A
            t.node_tree.links.new(a.outputs["Color"],k.inputs["Roughness"])
        M[key]=t

def mesh(n,g,ks,flags):
    v,f,u,K=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="H356 swept and molded UV")
    for k in ks:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,uv in zip(p.loop_indices,u[j]):L.data[i].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def get(O,key):
    matches=[o for n,o in O.items() if key in n]
    if len(matches)!=1:raise ValueError(f"missing or duplicated part {key} ({len(matches)})")
    return matches[0]

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def move(a):
    return Matrix.Translation((0.,0.,ZC))@Matrix.Rotation(a,4,"X")@Matrix.Translation((0.,0.,-ZC))

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update();s=bpy.context.scene
    return s,{o.name:o for o in s.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=16:raise ValueError(f"expected sixteen individually editable components, got {len(O)}")
    welded=0;vol={}
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        want=0 if any(q in n for q in ("grip","housing","sealing lip","collar","bearing")) and "thumb" not in n else 2
        v=b.calc_volume(signed=True)
        if (chi!=want or v<=0 or any(not e.is_manifold for e in b.edges) or
                any(f.calc_area()<1.e-15 for f in b.faces) or not o.data.uv_layers.active):
            raise ValueError(f"invalid closed component {n,chi,want,v}")
        welded+=len(b.verts);vol[n]=v;b.free()
    V=np.asarray([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(V,axis=0)*1e3
    if not (385<dm[0]<405 and 253<dm[1]<276 and 704<dm[2]<716):
        raise ValueError(f"overall primitive size mismatch {dm}")
    get_tree=lambda k:tree(get(O,k))
    B=get_tree(BODY);L=get_tree(COLLAR);H=get_tree(CROWN);P=get_tree("fixed sealing lip")
    G=get(O,DRUM)
    if not H.overlap(P):raise ValueError("separate dark lip does not seat in the head")
    if not all(H.overlap(get_tree(k)) for k in ("ready mark near","ready mark far")):
        raise ValueError("state marks are floating above the fitted housing")
    if not B.overlap(L):raise ValueError("liner retaining collar does not seat at the mouth")
    # Deep shell, open liner, and no pedal/pretend hole behaving like A161.
    well=[]
    for x in (-.109,-.052,0.,.052,.109):
        for y in (-.049,0.,.049):
            r=B.ray_cast((x,y,.549),(0.,0.,-1.),.550)[0]
            if r is None or not .018<r[2]<.029:raise ValueError(f"missing deep open shell floor {x,y,r}")
            if L.ray_cast((x,y,.530),(0.,0.,-1.),.065)[0] is not None:
                raise ValueError("removable liner has a plugged bore")
            well.append(round((.549-r[2])*1e3,5))
    d=[];stage=[]
    for a in range(0,181,15):
        W=move(a*pi/180);T=tree(G,W@G.matrix_world)
        if any(T.overlap(q) for q in (H,P,B,L,get_tree("left stationary bearing"),get_tree("right stationary bearing"))):
            raise ValueError(f"rotary housing mechanical interference at {a} degrees")
        blocked=[0,0];deep=[0,0]
        for x in np.linspace(-.063,.063,9):
            for y in (-.020,-.010,0.,.010,.020):
                hi=T.ray_cast((x,y,.743),(0.,0.,-1.),.322)[0]
                lo=T.ray_cast((x,y,.467),(0.,0.,1.),.289)[0]
                if hi is None or lo is None or hi[2]-lo[2]<.079:raise ValueError(f"through throat or missing blocker {a,x,y,hi,lo}")
                top=hi[2]-ZC;bottom=ZC-lo[2]
                if top>.088:blocked[0]+=1
                if bottom>.088:blocked[1]+=1
                if top<.058:deep[0]+=1
                if bottom<.058:deep[1]+=1
                if a in (0,180):
                    r=top if a==0 else bottom
                    if not .014<r<.061:raise ValueError(f"blind handoff cup depth missing {a,x,y,r}")
                    d.append(round((.1038-r)*1e3,5))
        if ((a==0 and (deep[0],blocked[1])!=(45,45)) or
                (a==180 and (blocked[0],deep[1])!=(45,45)) or
                (a==90 and tuple(blocked)!=(45,45)) or
                (blocked[0]<45 and blocked[1]<45)):
            raise ValueError(f"two-sided barrier lost at {a} degrees {blocked,deep}")
        stage.append((a,*deep,*blocked))
        for k in ("rotating crank arm","rotating soft thumb cap"):
            o=get(O,k);Q=tree(o,W@o.matrix_world)
            if Q.overlap(H) or Q.overlap(P):raise ValueError(f"manual control clashes {k,a}")
    ducts=0
    for s,k in ((-1.,"left"),(1.,"right")):
        q=get_tree(k+" stationary bearing");p=get_tree(k+" spindle")
        if q.overlap(p) or not p.overlap(tree(G)) or not q.overlap(H):
            raise ValueError(f"journal, cheek or axle mounting invalid {k}")
        for a in np.linspace(0.,2*pi,24,endpoint=False):
            if q.ray_cast((s*.119,.0107*cos(a),ZC+.0107*sin(a)),(s,0.,0.),.050)[0] is not None:
                raise ValueError(f"actual blind shaft housing {k,a}")
            ducts+=1
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            magic,version,filelen,jlen,kind=struct.unpack("<4sIIII",f.read(20));J=json.loads(f.read(jlen))
        if magic!=b"glTF" or version!=2 or kind!=0x4e4f534a or len(J.get("images",[]))<2:
            raise ValueError("baked portable material packing absent")
        if any("bufferView" not in q for q in J["images"]):
            raise ValueError("external image leaves the local GLB incomplete")
        if len(J.get("meshes",[]))!=16:raise ValueError("GLB component count differs")
        for me in J["meshes"]:
            for p in me["primitives"]:
                if "TEXCOORD_0" not in p["attributes"]:raise ValueError("missing portable UV")
    return {"format":fmt,"parts":len(O),"welded_vertices":welded,"bounds_mm":np.round(dm,5).tolist(),
            "manifold_positive_closed":16,"deep_shell_open_floor_rays":len(well),"well_from_probe_depth_mm":[min(well),max(well)],
            "bearing_open_bore_rays":ducts,"interference_checked_rotor_and_drive_angles":[r[0] for r in stage],
            "ray_state_columns":["degrees","top_cup","bottom_cup","top_blocked","bottom_blocked"],
            "blind_transfer_states":stage,"rotor_surface_rays":len(stage)*90,
            "pocket_depth_mm_over_90_probes":[min(d),max(d)],
            "scope":"rotary and support mesh geometry only; no performance or real safety rating"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[mesh(*q) for q in parts()]
    P[0]["scope"]="Original home nursery digital asset; two separate transfer states with no direct through-aperture, not an odor or safety claim."
    P[0]["references"]="https://support.momcozy.com/article/55897868238233 ; https://www.lababyco.com/products/item/493"
    for o in P:
        if DRUM in o.name or any(k in o.name for k in ("spindle","end plug","drive hub","crank","thumb cap")):
            o["axis"]="X at y=0.000, z=0.607 m; receiving at 0 deg, transfer at 180 deg"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf-8")
        print(ID+" "+json.dumps(A),flush=True)

def mechanism(n):
    return not any(k in n for k in (BODY,"base grip",COLLAR))

def moves(n):
    return any(k in n for k in (DRUM,"spindle","end plug","drive hub","crank","thumb cap"))

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.115,.096,.072,1.)
    m.inputs["Roughness"].default_value=.88;m.inputs["Specular IOR Level"].default_value=.185
    if view=="transfer":
        # Displaced maintenance-photo layout only, actual asset never altered.
        for n,o in O.items():
            if not mechanism(n):o.hide_render=True;continue
            rise=Matrix.Translation((0.,-.019,.012))
            pitch=move(223*pi/180)
            spin=move(pi) if moves(n) else Matrix.Identity(4)
            o.matrix_world=rise@pitch@spin@o.matrix_world
        floor.location.z=.3439
    else:floor.location.z=-.00025
    bpy.context.view_layer.update()
    V={"hero":((.891,-1.095,.918),(.016,0.,.354),.866,1.12,-1.35),
       "receive":((.435,-.480,1.365),(.022,-.006,.625),.552,.81,-1.54),
       "transfer":((.511,-.584,.992),(.023,-.010,.604),.556,.78,-1.49)}
    P,A,S,R,E=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    w=sc.world.node_tree.nodes["Background"]
    w.inputs["Strength"].default_value=.180;w.inputs["Color"].default_value=(.243,.204,.162,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            off=(-.471,-.427,.629) if view=="hero" else (-.286,-.274,.391)
            o.data.energy=132. if view=="hero" else 66.
            o.data.size=.520 if view=="hero" else .350;o.data.size_y=.210
            o.data.color=(1.,.906,.790)
        elif o.location.y>0:
            off=(.411,.333,.519) if view=="hero" else (.343,.213,.298)
            o.data.energy=89. if view=="hero" else 46.
            o.data.size=.369;o.data.size_y=.161;o.data.color=(.903,.954,1.)
        else:
            off=(.530,-.468,.235) if view=="hero" else (.355,-.251,.270)
            o.data.energy=46. if view=="hero" else 22.
            o.data.size=.351;o.data.size_y=.209;o.data.color=(1.,.940,.865)
        o.location=tuple(x+y for x,y in zip(A,off));orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","receive","transfer"),default="hero")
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
