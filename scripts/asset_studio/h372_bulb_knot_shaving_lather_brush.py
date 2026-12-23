"""H372 'Rook', a self-standing synthetic shaving-lather brush.

Original low broad palm handle with a molded recessed cup, a true
captured round synthetic knot and a wide low bulb loft with individual
closed fibers. No powder wand, coating machine, razor or human use.
Geometry and styling only; no wet lather/skin, wear or force testing.
Optional pairing reads the unchanged H371 r01 beside it for photography.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,exp
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H372"
CORE="short fluted palm handle with recessed cup"
FOOT="sunken dark self-standing counter foot"
KNOT="captive circular synthetic tuft bonding seat"
RET="dark molded internal collar below throat"
TIP_NAMES=("dense broad synthetic pile A","dense broad synthetic pile B","dense broad synthetic pile C")
N=5376
R0=.01256
LIP=.04530
GOLD=.6180339887498949
O={}
REFS="https://www.simpsonshavingbrushes.com/store/brushes/synthetic-fibre-brushes/trafalgar-T3-synthetic-fibre-faux-ivory/ ; https://www.muehle-shaving.com/en/CLASSIC-Shaving-Brush/33-K-256 ; https://www.omegabrush.com/e1863-evo-omega-sinthetic-fiber-shaving-brush/?lang=en"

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

def step(t):
    v=max(0.,min(1.,float(t)));return v*v*(3.-2.*v)

def handle():
    P=((.00260,.00345),(.00260,.01061),(.00265,.01512),(.00276,.01710),
       (.00311,.01828),(.00396,.01910),(.00517,.01962),(.00700,.01978),
       (.00927,.01942),(.01177,.01862),(.01431,.01757),(.01712,.01667),
       (.01989,.01569),(.02248,.01524),(.02468,.01515),(.02693,.01558),
       (.02917,.01640),(.03154,.01747),(.03396,.01870),(.03616,.01938),
       (.03834,.01946),(.04011,.01902),(.04179,.01867),(.04352,.01835),
       (.04447,.01793),(.04498,.01738),(.04524,.01657),(.04530,.01568),
       (.04527,.01496),(.04509,.01444),(.04460,.01408),(.04389,.01391),
       (.04206,.01380),(.04002,.01380),(.03850,.01377),(.03662,.01370),
       (.03546,.01346),(.03491,.01297),(.03453,.01218),(.03440,.01102),
       (.03435,.00851),(.03435,.00561),(.03435,.00216))
    def p(z,r,a):
        S=step((r-.0142)/.0014)
        y=step((z-.0096)/.0075)*(1.-step((z-.0358)/.0050))
        d=cos(6*a+.40+.088*cos(132*z))*.00046+cos(12*a+.4)*.000078
        q=r+d*y*S+.000088*r/.02*sin(3*a+.62)*sin(pi*max(0.,z-.003)/.0425)*S
        return (q*cos(a),q*sin(a),z+.000066*S*sin(3*a+.19)*step((z-.038)/.0078))
    return loops(P,p,248,False)

def foot():
    P=((0.,.01023),(0.,.01344),(.00019,.01499),(.00048,.01600),(.00094,.01657),
       (.00161,.01685),(.00246,.01677),(.00324,.01637),(.00387,.01562),(.00407,.01474),
       (.00407,.01320),(.00392,.01146),(.00357,.01036),(.00271,.00949),(.00180,.00942),(.00072,.00976))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),168)

def plug():
    P=((.03419,.00165),(.03419,.00725),(.03435,.01010),(.03467,.0122),(.03510,.01277),
       (.03584,.01302),(.03677,.01315),(.03789,.01322),(.03911,.01324),(.04039,.01322),
       (.04155,.01317),(.04250,.01300),(.04314,.01260),(.04338,.01197),(.04365,.01041),
       (.04365,.00762),(.04363,.00461),(.04361,.00198))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z+.000085*sin(5*a+.4)*(r/.0133)**2),192,False)

def collar():
    P=((.03740,.01260),(.03822,.01259),(.03966,.01270),(.04142,.01282),(.04272,.01281),
       (.04321,.01292),(.04346,.01310),(.04343,.01343),(.04324,.01391),(.04284,.01401),
       (.04172,.01403),(.03951,.01409),(.03844,.01399),(.03768,.01370),(.03738,.01326))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),198)

def seed(i):
    u=sqrt((i+.43)/(N+.17));a=2*pi*((i*GOLD)%1.)
    q=.54+.46*cos(1.114*i)+.040*sin(.3874*i)
    v=.5+.5*sin(2.3923*i+.631)
    L=.09286-.01425*u**2.28 + .00082*cos(4*a+.24)*u*u + .00072*sin(i*1.148+.3) + .00061*cos(7*a+.2)*u
    return u,a,q,v,L

def xyz(i,t,k=None):
    g,a,q,v,L=seed(i) if k is None else k
    r0=R0*g
    r1=r0*(1.782+.069*sin(3*a+.19)+.030*cos(7*a-.31))+.00103*g**1.5
    t0=max(0.,min(1.,(t-.133)/.867))
    r=r0+(r1-r0)*(t0**.81)+.00268*g*sin(pi*t0)**1.18
    r+=.000117*g*sin(6*pi*t0+.89*v)*(sin(pi*t0)**1.12)
    A=a+.083*g*step(t0)+.0187*g*sin(3*a-.54)*step(t0)+.00301*sin(4*pi*t0+v)*sin(pi*t0)*g
    x=r*cos(A)+.000413*t*t;y=r*sin(A)+.000162*sin(1.35*pi*t)*t
    b=.03967+.000213*sin(a*3.3+i*.31)+.000157*g
    z=b+(L-b)*t+.00125*g*sin(pi*t)**1.28*(.92-.20*t)
    return np.array((x,y,z))

def yarn(group):
    I=list(range(group,N,3));J=16;L=7;V=[];F=[];U=[]
    t=np.linspace(0.,1.,J);angles=2*pi*np.arange(L)/L
    for i in I:
        k=seed(i);g,a,q,v,h=k
        T=np.asarray([xyz(i,float(x),k) for x in t])
        d=np.diff(T,axis=0)
        W=np.vstack((d[0],d[:-1]+d[1:],d[-1]));W/=np.linalg.norm(W,axis=-1)[:,None]
        u=np.array((cos(a),sin(a),0.));K=u-W*(W@u)[:,None];K/=np.linalg.norm(K,axis=-1)[:,None]
        A=np.cross(W,K);rad=.000091+.000017*q+.000009*v
        # Fine commercial tapered synthetic-looking strands; a subtle
        # tiny crimp is shared locally, not an uncorrelated fuzzy volume.
        r=rad*(.955-.608*t**3.9-.22*t**18)+.000005
        phase=angles[None,:]+.04*np.arange(J)[:,None]
        Q=T[:,None,:]+r[:,None,None]*(K[:,None,:]*np.cos(phase)[:,:,None]+A[:,None,:]*np.sin(phase)[:,:,None])
        B=len(V);V.extend(map(tuple,Q.reshape(-1,3)))
        vx=.053+.876*((i*.7548776662466927)%1)
        va=(v-.5)*.050
        sg=.901+.046*q
        for z in range(J-1):
            for w in range(L):
                w1=(w+1)%L
                F.append((B+z*L+w,B+z*L+w1,B+(z+1)*L+w1,B+(z+1)*L+w))
                lo=.025+sg*t[z]+va*t[z]*(1.-t[z]);hi=.025+sg*t[z+1]+va*t[z+1]*(1.-t[z+1])
                U.append(((vx+.05*w/L,lo),(vx+.05*(w+1)/L,lo),(vx+.05*(w+1)/L,hi),(vx+.05*w/L,hi)))
        for j in (0,J-1):
            c=len(V);V.append(tuple(T[j]));lo=.025+sg*t[j]
            for w in range(L):
                F.append((B+j*L+w,B+j*L+(w+1)%L,c));U.append(((vx+.05*w/L,lo),(vx+.05*(w+1)/L,lo),(vx+.024,lo+.0004)))
    return V,F,U

def spec():
    v={ID+" "+n:c for n,c in ((CORE,2),(FOOT,0),(KNOT,2),(RET,0))}
    return dict(v,**{ID+" "+n:2*len(range(i,N,3)) for i,n in enumerate(TIP_NAMES)})

def parts():
    for n,g,k,c in ((CORE,handle,"sage",2),(FOOT,foot,"foot",0),(KNOT,plug,"base",2),(RET,collar,"foot",0)):
        yield ID+" "+n,g(),k,c
    for i,n in enumerate(TIP_NAMES):
        yield ID+" "+n,yarn(i),"bristle",2*len(range(i,N,3))

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1344,dtype=np.float32)[None,:];v=np.linspace(0.,1.,768,dtype=np.float32)[:,None]
    a=.558+.039*np.cos(2*pi*(177*u+121*v))+.036*np.sin(2*pi*(231*u-189*v))+.020*np.sin(2*pi*(347*u+278*v))
    r=.649+.038*np.sin(2*pi*(98*u+12*v))+.028*np.cos(2*pi*(178*u-23*v))
    vv=v+.028*np.sin(2*pi*(3.19*u+.09))+.020*np.cos(2*pi*(10.2*u-.11))
    def ease(t):
        t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
    z0=ease((vv-.15)/.34);z1=ease((vv-.656)/.239)
    # sRGB synthetic knot gradient; no species hair or copied brand pattern.
    colors=np.stack(((.534-.238*z0)+.592*z1,(.405-.193*z0)+.562*z1,
                     (.303-.151*z0)+.486*z1),axis=-1)
    factor=1.+.031*np.cos(2*pi*(21*u+.61*v))+.014*np.cos(2*pi*(89*u+2*v))
    color=np.clip(colors*factor[:,:,None],0.,1.)
    A=image_from_values(ID+" matte pebbled palm handle surface",a,T/"stoneware-sage-rough.png","Non-Color")
    C=image_from_values(ID+" swept synthetic pile directional surface",r,T/"tapered-bristles-rough.png","Non-Color")
    B=image_from_values(ID+" hand assembled two-tone synthetic pile",color,T/"bristle-zone-colors.png","sRGB")
    for k,n,c,r,t,z in (
        ("sage","deep eucalyptus satinated ceramic-touch palm grip",(.088,.171,.129),.553,A,None),
        ("foot","quiet charcoal olive self-standing pad and throat liner",(.035,.045,.035),.69,None,None),
        ("base","dark synthetic knot bonding cup crest",(.114,.078,.060),.68,None,None),
        ("bristle","oat and chestnut wet-lather synthetic looking knots",(.431,.312,.235),.64,C,B)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r
        p.inputs["Specular IOR Level"].default_value=.245 if k=="sage" else .223
        p.inputs["Sheen Weight"].default_value=.24 if k=="bristle" else .035
        p.inputs["Sheen Roughness"].default_value=.665
        for im,coord in ((t,"Roughness"),(z,"Base Color")):
            if im:
                j=w.nodes.new("ShaderNodeTexImage");j.image=im;w.links.new(j.outputs["Color"],p.inputs[coord])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H372 grip skin and individual loft-axis laid UV")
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

def assess(B):
    H=get(B,CORE);F=get(B,FOOT);C=get(B,RET);P=get(B,KNOT)
    for a,b,n in ((H,F,"ground foot"),(H,P,"socket floor knot seat"),(P,C,"buried locking collar"),(H,C,"cup internal guide")):
        if not a.overlap(b):raise ValueError(f"nonfunctional grip-to-knot structure {n}")
    support=[]
    for r in (.0112,.0125,.0138,.0150):
        for a in np.linspace(0.,2*pi,26,endpoint=False):
            o=(r*cos(a),r*sin(a),-.002)
            p=F.ray_cast(o,(0.,0.,1.),.008)[0]
            if p is None or not -.00001<p[2]<.00028:raise ValueError("false upright footing geometry")
            support.append(p[2]*1e3)
    void=0
    for r in (.0020,.0063,.0102,.0123):
        for a in np.linspace(0.,2*pi,26,endpoint=False):
            o=(r*cos(a),r*sin(a),.055)
            p=H.ray_cast(o,(0.,0.,-1.),.035)[0]
            if p is None or not .03421<p[2]<.03504:raise ValueError("knot planted into solid cap or false hollow cup")
            void+=1
    roots=[];central=[];outer=[];flt=[]
    for g,k in enumerate(TIP_NAMES):
        T=get(B,k)
        # Finite production clusters after actual reopen, not analytical
        # envelope assertions: the real fibers cannot enter the hard rim.
        if H.overlap(T) or C.overlap(T):
            raise ValueError(f"individual lather fibers cross ceramic throat or retained collar {k}")
        for i in range(g,N,53):
            if i%3!=g:continue
            state=seed(i);u=state[0]
            p=xyz(i,0.,state);q=xyz(i,1.,state)
            n=T.find_nearest(p)[3];m=T.find_nearest(q)[3]
            R=P.ray_cast((p[0],p[1],.056),(0.,0.,-1.),.03)[0]
            if R is None or n is None or m is None or n>.00012 or m>.000055 or not .00235<R[2]-p[2]<.00448:
                raise ValueError(f"digital actual root/tip absent after roundtrip {i,n,m,R,p,q}")
            roots.append((R[2]-p[2])*1e3)
            if u<.26:central.append((q[2]-LIP)*1e3)
            if u>.88:outer.append((q[2]-LIP)*1e3)
            if u>.83:flt.append(sqrt(q[0]**2+q[1]**2)*1e3)
    if len(roots)<96 or len(central)<4 or len(outer)<19 or min(central)-max(outer)<7.5 or max(flt)<23.0:
        raise ValueError(f"not physically broad rounded dense brush form {len(roots),central,outer,flt}")
    return {"true_dry_standing_foot_rays":len(support),"visible_ceramic_knot_socket_depth_samples":void,
            "count_of_real_present_fine_brush_fibers":N,"both_ends_sampled_distinct_fiber_count":len(roots),
            "actual_root_seated_below_knot_mm":[min(roots),max(roots)],
            "actual_crown_central_loft_tip_samples":len(central),"center_tip_above_mouth_mm":[min(central),max(central)],
            "actual_outer_loft_tip_samples":len(outer),"outer_tip_above_mouth_mm":[min(outer),max(outer)],
            "actual_visible_outer_bloom_radius_sample_range_mm":[min(flt),max(flt)]}

def audit(out,fmt):
    sc,OB=load(out,fmt);target=spec()
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid closed brush knot or handle component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)));del V
    dm=np.ptp(A,axis=0)*1e3
    if not (46.1<dm[0]<54.5 and 46.1<dm[1]<54.5 and 91.8<dm[2]<95.8):
        raise ValueError(f"unexpected short palm brush height or bulb envelope {dm}")
    Q=assess({n:tree(o) for n,o in OB.items()})
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent brush parts or embedded visual material maps missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"upright_dry_brush_bounds_mm":np.round(dm,6).tolist(),
            **Q,"scope":"digital geometry only. No water treatment, performance, hair type, skin, force or safe-use testing"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Independent self-standing short palm wet-lather shaving brush. No powder applicator use, human shaving, foam, force or wet performance tested."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def pair_stage(out,OB):
    f=out.parents[1]/"H371"/"r01"/"H371.glb"
    if not f.is_file():raise FileNotFoundError("Optional paired view needs existing H371 r01 native export: "+str(f))
    sc=bpy.context.scene;before=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    stage=[o for o in sc.objects if o not in before and o.type=="MESH"]
    if len(stage)!=7:raise ValueError("paired view only uses validated seven-component H371 bowl")
    for o in stage:
        if any(k in o.name for k in ("underlid","lid landing","ash lid","lid pull")):
            o.hide_render=True
        else:o.matrix_world=Matrix.Translation((-.096,.022,0.))@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.00020
    if view=="paired":pair_stage(out,OB)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.081,.056,.040,1.);p.inputs["Roughness"].default_value=.898
    p.inputs["Specular IOR Level"].default_value=.171
    V={"hero":((.113,-.146,.143),(.000,-.001,.045),.115,1.13,-1.76,.090),
       "knot":((-.047,-.100,.143),(.000,-.001,.068),.073,.94,-1.75,.064),
       "socket":((.063,-.108,.077),(.000,0.,.044),.070,.89,-1.60,.057),
       "paired":((.112,-.185,.155),(-.065,.009,.040),.239,.77,-1.74,.116)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.177;k.inputs["Color"].default_value=(.261,.219,.183,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.06,-.61,.92) if view!="socket" else (-1.14,-.61,.48)
            l.data.energy=1235*side;l.data.size=.95*s0;l.data.size_y=.42*s0;l.data.color=(1.,.886,.801)
        elif l.location.y>0:
            o=(.75,.92,.98);l.data.energy=1015*side;l.data.size=.84*s0;l.data.size_y=.41*s0;l.data.color=(.887,.936,1.)
        else:
            o=(1.11,-.86,.39);l.data.energy=353*side;l.data.size=.93*s0;l.data.size_y=.37*s0;l.data.color=(1.,.935,.857)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","knot","socket","paired"),default="hero")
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
