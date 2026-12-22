"""H351 separate U-cut toilet foot platform, original dry digital furnishing.

Visual typology reference: Squatty Potty Original/Slim Teak product
photographs, not its design or any claimed health effects. Exact local A115
ceramic mesh is a geometry witness and staging object only, never exported
or edited. No instructions, stool load, slip, posture or medical benefits.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,hypot,exp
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

ID="H351"
YFIT=-.213
AP=.129
FR=.156
NW=.1519
OUT=.315
PC=.997
PA=.315
PT=.590
PR=.267
DEP=.0049
M={}
FEET=[(s,p) for s in (-1.,1.) for p in (-1.,1.)]
LANES=(.178,.093,.012,-.095,-.199)

def ease(t):
    a=max(0.,min(1.,float(t)));return a*a*(3-2*a)

def around(n,c=True):
    return [(i,(i+1)%n) for i in range(n if c else n-1)]

def place(a,t):
    p=abs(cos(a));ss=sin(a)
    xl=(NW+.0013*cos(3*a))*ss
    yl=AP-.1492*p**1.05
    xo=(OUT-.0090*ease((abs(a)-1.37)/.225))*ss
    yo=AP-(FR+AP)*p**.89
    end=.0055*ease((abs(a)-1.45)/.121)*(cos(2*pi*t)**2)
    return xl+(xo-xl)*t,yl+(yo-yl)*t-end

def Zs(x,y):
    return .1624+.0091*(y+FR)/(AP+FR)+.00134*(abs(x)/OUT)**2.4

def pad_distance(a,t):
    return hypot((abs(a)-PC)/PA,(t-PT)/PR)

def board_position(a,t,end=0.):
    x,y=place(a,t)
    d=pad_distance(a,t)
    top=Zs(x,y)-DEP*(1.-ease((d-.86)/.156))
    if end==1.:return x,y,Zs(x,y)-.0295
    return x,y,top

def deck():
    na=230;nt=42
    A=np.linspace(-pi/2,pi/2,na);B=np.linspace(0.,1.,nt)
    V=[];F=[];UV=[]
    for side in (0.,1.):
        for i,a in enumerate(A):
            for j,t in enumerate(B):
                x,y,z=board_position(float(a),float(t),side)
                if j==0: x2,y2=place(a,.016);x,y=x2,y2
                elif j==nt-1:x2,y2=place(a,.984);x,y=x2,y2
                if i in (0,na-1):y-=.00128
                V.append((x,y,z))
    dim=na*nt
    for L in (0,dim):
        for i,j in around(na,False):
            for t,q in around(nt,False):
                a,b,c,d=L+i*nt+t,L+i*nt+q,L+j*nt+q,L+j*nt+t
                F.append((a,b,c,d))
    S=[(i,0) for i in range(na-1)]+[(na-1,i) for i in range(nt-1)]+[(i,nt-1) for i in range(na-1,0,-1)]+[(0,i) for i in range(nt-1,0,-1)]
    G=[[a*nt+t for a,t in S]]
    for fa,ds in ((.995,.00185),(1.,.0051),(1.,.0216),(.994,.027)):
        Q=[]
        for i,j in S:
            a,t=A[i],B[j];x,y=place(a,t)
            if j==0:x,y=place(a,.016*(1.-(fa-.994)/.006))
            elif j==nt-1:x,y=place(a,1.-.016*(1.-(fa-.994)/.006))
            if i in (0,na-1):y-=.00014+(.00114*(1.-(fa-.994)/.006))
            Q.append(len(V));V.append((x,y,Zs(x,y)-ds))
        G.append(Q)
    G.append([a*nt+t+dim for a,t in S])
    for i,j in around(len(G),False):
        for k,t in around(len(S)):F.append((G[i][k],G[i][t],G[j][t],G[j][k]))
    for f in F:UV.append(tuple((.5+V[j][0]/.648,.504+V[j][1]/.338) for j in f))
    return V,F,UV,[0]*len(F)

def pad(s):
    n=192
    nr=48
    # Oval conforms to the maple path field, with true inset scalloped grooves.
    radii=[(q,1.) for q in np.linspace(.024,.960,nr)]+[(.987,.70),(1.,.36),(.987,0.),(.916,-.48),(.878,-.73),
        (.743,-.80),(.522,-.80),(.228,-.80),(.078,-.80)]
    def gc(a,t):
        # Five optional ridged/negative lanes follow the field instead of a normal-map illusion.
        z=0.
        for B in LANES:
            corr=.019*sin(7.3*(a-PC)+1.02)
            z+=exp(-((t-PT-B-corr)/.025)**2)*ease((PA*.92-abs(a-PC))/.112)
        return min(.97,z)
    V=[];F=[];UV=[]
    for r,b in radii:
        for q in np.linspace(0.,2*pi,n,endpoint=False):
            a=PC+PA*r*cos(q);t=PT+PR*r*sin(q);x,y=place(s*a,t)
            z0=Zs(x,y)
            z=z0-.00325+.00458*b-.00187*gc(a,t)*(max(0.,b)**.7)*ease((.983-r)/.17)
            V.append((x,y,z))
    o=len(radii)
    for i,j in around(o,False):
        for a,b in around(n):
            F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            UV.append(tuple((.5+(V[k][0]-s*.197)/.288,.5+(V[k][1]-.015)/.274) for k in F[-1]))
    for idx in (0,o-1):
        i=len(V);a=np.mean(V[idx*n:idx*n+n],axis=0);V.append(tuple(a))
        for k,j in around(n):
            F.append((idx*n+k,idx*n+j,i))
            UV.append(tuple((.5+(V[h][0]-s*.197)/.288,.5+(V[h][1]-.015)/.274) for h in F[-1]))
    return V,F,UV,[0]*len(F)

def Pn(s,p,z):
    i=.205 if p<0 else .254
    j=-.060 if p<0 else .075
    t=ease((.125-z)/.107)
    return s*(i+.0096*t),j+p*.0063*t

def turned(s,p,profile,slot=False,n=98):
    V=[];F=[];UV=[]
    for h,r,w in profile:
        x,y=Pn(s,p,h)
        for a in np.linspace(0.,2*pi,n,endpoint=False):
            k=.00065*max(0.,cos(11*a))**2*ease((h-.004)/.010)*ease((.016-h)/.004) if slot else 0.
            V.append((x+(r+k)*cos(a),y+(w+k)*sin(a),h))
    for i,j in around(len(profile),False):
        for a,b in around(n):
            F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            UV.append(((a/n,i/len(profile)),((a+1)/n,i/len(profile)),((a+1)/n,j/len(profile)),(a/n,j/len(profile))))
    for i in (0,len(profile)-1):
        h=profile[i][0];x,y=Pn(s,p,h);a=len(V);V.append((x,y,h))
        for j,k in around(n):
            F.append((i*n+j,i*n+k,a))
            UV.append(((.5+.45*cos(2*pi*j/n),.5+.45*sin(2*pi*j/n)),(.5+.45*cos(2*pi*k/n),.5+.45*sin(2*pi*k/n)),(.5,.5)))
    return V,F,UV,[0]*len(F)

def leg(s,p):
    return turned(s,p,((.0100,.0182,.01545),(.0117,.02241,.01712),(.0169,.02241,.01716),
        (.02486,.02087,.01764),(.0439,.02084,.01671),(.0655,.0218,.01733),(.0905,.02523,.01833),
        (.1166,.0294,.0205),(.1296,.0325,.02265),(.1376,.0349,.0247),(.1449,.0334,.02390),
        (.1472,.0304,.02167),(.1482,.0156,.01295)))

def sole(s,p):
    P=(
      (.01972,.0138,.01035),(.01988,.0182,.01433),(.01867,.02258,.01724),(.0158,.02448,.01950),
      (.01221,.02624,.02025),(.00710,.02728,.0217),(.00382,.02781,.02213),(.00143,.02763,.02189),
      (.00019,.02685,.02118),(.00019,.02480,.01960),(.00141,.02410,.01900),(.001585,.02293,.01806),(.00019,.02185,.01722),
      (.00019,.01920,.01514),(.00108,.01848,.01453),(.00112,.01758,.01382),(.00019,.01660,.01299),
      (.00019,.00613,.00496))
    return turned(s,p,P,True,n=116)

def parts():
    q=[(ID+" continuous U carved ash tread",deck(),("ash",)),
       (ID+" left inset contoured footbed",pad(-1.),("moss",)),
       (ID+" right inset contoured footbed",pad(1.),("moss",))]
    for a,s in (("left",-1.),("right",1.)):
        for b,p in (("forward",-1.),("back",1.)):
            q.extend(((ID+f" {a} {b} splayed solid leg",leg(s,p),("warm",)),
                      (ID+f" {a} {b} elastomer ground pad",sole(s,p),("dark",))))
    return q

def fixture_path(out):return out.parents[2]/"A115"/"A115.glb"

@lru_cache(maxsize=2)
def actual_ceramic(p):
    with p.open("rb") as f:
        a,b,n,z,k=struct.unpack("<4sIIII",f.read(20))
        if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("existing A115 project GLB not usable")
        d=json.loads(f.read(z));z,m=struct.unpack("<II",f.read(8));B=f.read(z)
    def read(i):
        q=d["accessors"][i];v=d["bufferViews"][q["bufferView"]]
        dt={5126:"<f4",5125:"<u4",5123:"<u2",5121:"<u1"}[q["componentType"]]
        n={"SCALAR":1,"VEC3":3}[q["type"]];offset=q.get("byteOffset",0)+v.get("byteOffset",0)
        if v.get("byteStride",np.dtype(dt).itemsize*n)!=np.dtype(dt).itemsize*n:
            raise ValueError("original A115 dense positions were changed")
        return np.frombuffer(B,dtype=dt,offset=offset,count=q["count"]*n).reshape(-1,n)
    N=d["nodes"];node=next(a for a in N if "连体陶瓷壳" in a.get("name",""))
    if any(key in node for key in ("matrix","rotation","translation","scale")) or any(N.index(node) in a.get("children",[]) for a in N):
        raise ValueError("existing A115 skirt mesh transform changed")
    V=[];F=[]
    for q in d["meshes"][node["mesh"]]["primitives"]:
        X=read(q["attributes"]["POSITION"])[:,[0,2,1]].copy();X[:,1]*=-1
        a=len(V);V.extend(tuple(k) for k in X)
        F.extend(tuple(a+int(k) for k in t) for t in read(q["indices"]).reshape(-1,3))
    D=np.asarray(V);return V,F,D

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.33
    M[k]=t;return t

def materials(out):
    shade("ash","pale golden steamed ash feet deck",(.438,.286,.168),.50,.0)
    shade("moss","deep fern soft tread pads",(.137,.198,.126),.687,.0)
    shade("warm","smoked terracotta understructure",(.193,.106,.072),.603,.069)
    shade("dark","charcoal soft molded crescent feet",(.090,.070,.053),.749,.0)
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];v=u.T
    tw=2*pi
    grain=(.5+.5*np.cos(tw*(43*v+4.8*u+.71*np.sin(tw*(1.3*u+.25*v)))))**8
    soft=.018*np.sin(tw*(4.4*u+3.6*v))+.013*np.cos(tw*(12.1*u-.72*v))
    q=np.dstack((.730-.112*grain+soft,.613-.100*grain+soft*.86,.474-.077*grain+soft*.71))
    z=.512+.101*grain+.026*np.cos(tw*(231*v+11*u))
    R=.684+.056*np.sin(tw*(271*u+419*v))*np.cos(tw*(203*u-307*v))+.031*np.sin(tw*(377*u+251*v))
    a=image_from_values(ID+" warm ash linear floor grain",q,T/"steam-ash-color.png","sRGB")
    b=image_from_values(ID+" soft wood warm texture roughness",z,T/"ash-grain-soft-rough.png","Non-Color")
    c=image_from_values(ID+" matte foot and powder micro texture",R,T/"fern-tread-roughness.png","Non-Color")
    for k in M:
        n=M[k].node_tree;i=n.nodes.new("ShaderNodeTexImage");i.image=b if k=="ash" else c
        n.links.new(i.outputs["Color"],n.nodes["Principled BSDF"].inputs["Roughness"])
        if k=="ash":
            i=n.nodes.new("ShaderNodeTexImage");i.image=a
            n.links.new(i.outputs["Color"],n.nodes["Principled BSDF"].inputs["Base Color"])

def mesh(n,g,keys):
    v,f,uv,K=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="U deck grain and tread pad atlas")
    for k in keys:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,q in zip(p.loop_indices,uv[j]):L.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons])

def raw(v,f):
    return BVHTree.FromPolygons(v,f,all_triangles=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=11:raise ValueError("fixture or unexpected item included in standalone foot platform")
    nv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError(f"not an editable solid {n}")
        d=len(b.verts)-len(b.edges)+len(b.faces)
        if d!=2 or not o.data.uv_layers.active:raise ValueError(f"bad original hull or UV {n,d}")
        nv+=len(b.verts);b.free()
    vv=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(vv,axis=0)*1e3
    if not (610.<dm[0]<642. and 275.<dm[1]<292. and 164.<dm[2]<179. and .00017<vv[:,2].min()<.00022):
        raise ValueError(f"unexpected stool shape {dm}")
    G=lambda t:next(o for n,o in O.items() if t in n)
    A=tree(G("U carved"));T=[tree(G(t+" inset")) for t in ("left","right")]
    if not all(A.overlap(x) for x in T) or T[0].overlap(T[1]):raise ValueError("two distinct inset foot pads failed to seat")
    h=[];floors=0
    for i,s in (("left",-1.),("right",1.)):
        for j,p in (("forward",-1.),("back",1.)):
            L=tree(G(i+" "+j+" splayed"));Q=tree(G(i+" "+j+" elastomer"))
            if not (L.overlap(Q) and L.overlap(A)) or Q.overlap(A):
                raise ValueError(f"separate grounded sole, leg or deck interface missing {i,j}")
            x,y=Pn(s,p,.00019)
            for t in np.linspace(0,2*pi,12,endpoint=False):
                for r in (.008,.0202,.0262):
                    q=Q.ray_cast((x+r*cos(t),y+.784*r*sin(t),-.002),(0.,0.,1.),.007)[0]
                    if q is None or abs(q[2]-.00019)>.000045:raise ValueError("four actual pad grounds not co-planar")
                    floors+=1
                for qx in (.01802,.02345):
                    r=Q.ray_cast((x+qx*cos(t),y+.784*qx*sin(t),-.002),(0.,0.,1.),.007)[0]
                    if r is None or not .00062<r[2]<.00170:raise ValueError("molded ring grooves vanished under solid pad")
                    h.append((r[2]-.00019)*1e3)
    rs=[]
    for a in (PC-.100,PC,PC+.100):
        for b in LANES[1:4]:
            # b is the nominal radial field. Locate the original scooped path
            # and compare both sides of the same actual mesh tread trough.
            tc=PT+b+.019*sin(7.3*(a-PC)+1.02)
            for s,P in zip((-1.,1.),T):
                H=[]
                for t in (tc-.031,tc,tc+.031):
                    x,y=place(s*a,t)
                    f=P.ray_cast((x,y,.185),(0.,0.,-1.),.051)[0]
                    if f is None:raise ValueError("footbed tactile path not on actual upper surface")
                    H.append(f[2]-Zs(x,y))
                rr=.5*(H[0]+H[2])-H[1]
                if not .00076<rr<.00195:raise ValueError(f"visual footbed must have actual shallow relief {a,b,rr}")
                rs.append(rr*1000)
    V,F,D=actual_ceramic(fixture_path(out));O0=raw(V,F)
    # Independent hardware and existing ceramic are retained as separately
    # editable assets. Six forward pulls must clear the original skirt mesh.
    for y in (0.,-.012,-.027,-.045,-.077,-.109):
        W=Matrix.Translation((0.,YFIT+y,0.))
        if any(tree(o,W@o.matrix_world).overlap(O0) for o in O.values()):raise ValueError(f"original A115 intersects the footstool in digital pull preview {y}")
    clearance=[]
    for s in (-1.,1.):
        for y in (.022,.042,.062,.082,.103,.117):
            for z in (.151,.155,.159,.163):
                O0a=(s*.368,y+YFIT,z)
                p=O0.ray_cast(O0a,(-s,0.,0.),.366)[0]
                q=A.ray_cast((0.,y,z),(s,0.,0.),.36)[0]
                if p is None or q is None or not .0065<abs(q[0])-abs(p[0])<.033:
                    raise ValueError(f"actual A115 and contoured surround gap not plausible {s,y,z,p,q}")
                clearance.append((abs(q[0])-abs(p[0]))*1e3)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            q,b,n,z,k=struct.unpack("<4sIIII",f.read(20))
            if q!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("standalone actual GLB invalid")
            d=json.loads(f.read(z))
        imgs=d.get("images",[])
        if len(imgs)!=3 or any("bufferView" not in a for a in imgs):raise ValueError("wood and tread finish data missing in actual GLB")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),separate_native_parts=11,welded_vertices=nv,
        real_ground_support_rays=floors,visible_actual_footbed_recess_probes=len(rs),
        footbed_relief_depth_mm=[round(min(rs),4),round(max(rs),4)],real_molded_floor_groove_probes=len(h),
        floor_groove_depth_mm=[round(min(h),4),round(max(h),4)],actual_A115_reference_vertices=len(D),
        actual_A115_fit_minmax_mm=[round(min(clearance),4),round(max(clearance),4)],direct_notch_clearance_rays=len(clearance),
        actual_clear_pulled_positions=6,original_references_not_exported=True,no_load_slip_or_posture_claims=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*q) for q in parts()]
    O[0]["scope"]="Original low foot platform around this exact digital toilet skirt. A115 is not part of the asset. Geometry and depiction only, no posture, medical, slip, load or real-world compatibility claims."
    O[0]["references"]="Squatty Potty typology photos only. Original dished treads, leg proportions, joinery appearance, and U geometry."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def fitted(out,sc,O):
    root=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(fixture_path(out)),merge_vertices=True)
    A=[o for o in sc.objects if o not in root]
    if sum("连体陶瓷壳" in o.name for o in A)!=1:raise ValueError("actual A115 staging ceramic object missing")
    for o in A:o.name="Temporary "+o.name
    W=Matrix.Translation((0.,YFIT,0.))
    for o in O.values():o.matrix_world=W@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.107,.082,.062,1.);m.inputs["Roughness"].default_value=.903
    m.inputs["Specular IOR Level"].default_value=.21
    floor.location.z=.0
    if view=="fitted":fitted(out,sc,O)
    V={"hero":((.535,.540,.423),(0.,.0,.091),.760,.75),
       "tread":((.408,.292,.494),(.158,.010,.151),.428,.77),
       "fitted":((.554,-.958,.493),(0.,-.118,.357),1.135,.90)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.49,"tread":-1.64,"fitted":-1.79}[view]
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Strength"].default_value=.17;bg.inputs["Color"].default_value=(.253,.219,.183,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            q=(-.518,.453,.568) if view!="fitted" else (-.621,-.601,.810)
            o.data.energy=112. if view!="fitted" else 153.1
            o.data.size=.559;o.data.size_y=.194;o.data.color=(1.,.914,.795)
        elif o.location.y>0:
            q=(.446,-.270,.517) if view!="fitted" else (.484,.170,.822)
            o.data.energy=72.3 if view!="fitted" else 102.2
            o.data.size=.390;o.data.size_y=.151;o.data.color=(.881,.938,1.)
        else:
            q=(.423,.502,.233) if view!="fitted" else (.499,-.482,.231)
            o.data.energy=31.4
            o.data.size=.346;o.data.size_y=.171
        o.location=q;orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","tread","fitted"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    p0=a.project.resolve()
    if not (p0/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=p0/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
