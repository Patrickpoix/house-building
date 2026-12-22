"""H358 original spring-leaf slant brow tweezers with two-sided closing morph.

Reference type: Tweezerman full-size slant and Rubis Classic Slant. This is a
pair of parallel gripping lands on continuous spring strips, not an opposed
cutting jaw, hinge, micro-surgery tool, lash shaping clamp or tapered needle.
Original juniper enamel, cinnamon grip islands and satin silver tips. Digital
shape and spring travel only; no force, efficacy or use on a person is pictured.
"""
from pathlib import Path
from math import sin,cos,tan,atan,pi,copysign
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H358"
KEY="Press - parallel jaw alignment"
UP="upper spring steel"
DN="lower spring steel"
UO="upper cinnamon soft grip"
DO="lower cinnamon soft grip"
C={}
SX=.100
SY=.012
G=tan(25*pi/180)
X0=-.0484
X1=.0459

def E(t):
    q=max(0.,min(1.,t));return q*q*(3.-2.*q)

def gap(x):
    return -.000058+.004170*E((x+.0350)/.063)-.001635*E((x-.024)/.0180)

def pressed(x):
    return -.000058+.002135*E((x+.035)/.043)-.002065*E((x-.011)/.027)

def rolled(x):
    return .000050*sin(2*pi*(x+.025)/.075)*(1.-E((x-.020)/.018))

def thick(x):
    return .001305-.000444*E((x-.004)/.031)-.000434*E((x-.0362)/.0112)

def width(x):
    return .00312+.00150*E((x+.0453)/.030)-.00202*E((x+.002)/.041)-.00074*E((x-.035)/.0107)

def matrix_warp(x,y,h,s):
    return x+G*y*E((x-.036)/.0085),y,s*h

def uv(v):
    return .5+v[0]/SX,.5+v[1]/SY

def finish(V,Ca,F,M):
    U=[];j=0
    for f in F:
        a,b,c=(V[f[k]] for k in range(3))
        aa=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(aa)>1e-10: U.append(tuple(uv(V[i]) for i in f))
        else:
            i=j%11; x=.008+i*.0032
            corners=((x,.007),(x+.0028,.007),(x+.0028,.0098),(x,.0098))
            U.append(corners[:len(f)]);j+=1
    return V,Ca,F,U,M

def xs():
    mid=list(np.linspace(X0+.003,X1-.001,155))
    return [X0,X0+.00013,X0+.000355,X0+.000705,X0+.0011,X0+.00157,X0+.0021,X0+.0026,
            *mid,X1-.00060,X1-.00033,X1-.00018,X1-.00008,X1]

def spring(s):
    J=xs()
    V=[];Cl=[];F=[];K=[]
    shape=[]
    n=11
    for i,(u,v) in enumerate(((1.,1.),(-1.,1.),(-1.,-1.),(1.,-1.))):
        for j in range(n):
            a=(i*n+j-i)*pi/(2*(n-1))
            shape.append((u,v,cos(a),sin(a)))
    N=len(shape)
    for x in J:
        h=thick(x);w=width(x)
        back=E((x-X0)/.00295)
        nose=E((x-(X1-.00033))/.00033)
        if x > .0391:h-=.000034*nose
        h*=.74+.26*back
        w*=.64+.36*back
        w-=.000039*nose
        # Inside soles are nearly planar: only the four tiny corner radii roll the edge.
        r=min(.000173,.239*h)
        for u,v,cy,cz in shape:
            y=u*(w-r)+cy*r
            zz=v*(h/2-r)+cz*r+h/2
            z0=rolled(x)
            V.append(matrix_warp(x,y,gap(x)+zz+z0,s))
            Cl.append(matrix_warp(x,y,pressed(x)+zz+z0,s))
    for j in range(len(J)-1):
        x=(J[j]+J[j+1])/2
        for k in range(N):
            l=(k+1)%N;F.append((j*N+k,(j+1)*N+k,(j+1)*N+l,j*N+l))
            K.append((2 if x>.040 else 1) if x>.0306 else (2 if x<-.0434 else 0))
    for j in (0,len(J)-1):
        a=len(V);x=J[j]
        V.append(tuple(np.mean(V[j*N:(j+1)*N],axis=0)))
        Cl.append(tuple(np.mean(Cl[j*N:(j+1)*N],axis=0)))
        for k in range(N):
            F.append((j*N+k,j*N+(k+1)%N,a));K.append(2)
    return finish(V,Cl,F,K)

def scallop(x,y):
    u=x+.0078
    p=u-(.51*y+.085*y*(y/.003)**2)
    a=.5+.5*cos(2*pi*p/.00169)
    return .000169*a**4.7

def grip(s):
    N=272;V=[];C=[];F=[];K=[]
    # Sculpted oval pad with actual recessed thumb flutes, not ink stripes.
    ring= ((.053,-.000066),(.197,-.000066),(.391,-.000066),(.590,-.000067),
          (.810,-.000064),(.940,-.000061),(.979,-.000045),(.994,.000012),
          (1.,.000128),(.997,.000222),(.982,.000302),(.959,.000357),
          (.923,.000374),(.882,.000384),(.827,.000393),(.769,.000399),
          (.715,.000413),(.665,.000417),(.613,.000430),(.571,.000433),(.521,.000439),
          (.475,.000445),(.427,.000451),(.384,.000452),(.344,.000455),(.305,.000456),
          (.270,.000459),(.234,.000460),(.201,.000463),(.169,.000468),(.139,.000468),
          (.113,.000466),(.087,.000465),(.065,.000467),(.043,.000462),(.022,.000461))
    rest=ring[14:]
    dense=np.linspace(rest[0][0],rest[-1][0],110)
    zz=np.interp(dense,[q[0] for q in rest][::-1],[q[1] for q in rest][::-1])
    ring=ring[:14]+tuple(zip(dense,zz))
    for f,z in ring:
        for j in range(N):
            q=j*2*pi/N;p=cos(q);u=sin(q)
            x=-.0073+.02475*f*copysign(abs(p)**.70,p)
            y=.00268*f*copysign(abs(u)**.69,u)
            h=thick(x)+z+rolled(x)-scallop(x,y)*E(z/.00039)*E((1.-f)/.162)
            # Steel's flat center is wider than this pad all along its length.
            V.append((x,y,s*(gap(x)+h)))
            C.append((x,y,s*(pressed(x)+h)))
    for i in range(len(ring)-1):
        for k in range(N):
            t=(k+1)%N;F.append((i*N+k,i*N+t,(i+1)*N+t,(i+1)*N+k));K.append(0)
    for i in (0,len(ring)-1):
        c=len(V);z=ring[i][1];x=-.0073;y=0.
        h=thick(x)+z+rolled(x)-scallop(x,y)*E(z/.00039)
        V.append((x,y,s*(gap(x)+h)));C.append((x,y,s*(pressed(x)+h)))
        for k in range(N):
            F.append((i*N+k,i*N+(k+1)%N,c));K.append(0)
    return finish(V,C,F,K)

def parts():
    return [("H358 "+UP,spring(1.),("coat","steel","edge")),("H358 "+DN,spring(-1.),("coat","steel","edge")),
            ("H358 "+UO,grip(1.),("soft",)),("H358 "+DO,grip(-1.),("soft",))]

def materials(out):
    t=out/"textures";t.mkdir()
    U=np.linspace(0.,1.,2048,dtype=np.float32)[None,:]
    V=np.linspace(0.,1.,384,dtype=np.float32)[:,None]
    stone=.525+.037*np.sin(2*pi*(228*U-89*V))+.023*np.cos(2*pi*(120*U+87*V))+.013*np.cos(2*pi*(181*U+137*V))
    silver=.401+.050*np.sin(2*pi*(.9*U+175*V))+.021*np.sin(2*pi*(.4*U-117*V))+.014*np.sin(2*pi*(198*U-31*V))
    A=image_from_values(ID+" dark juniper baked",stone,t/"enamel-grain.png","Non-Color")
    B=image_from_values(ID+" lengthwise draw satin",silver,t/"satin-drawn-steel.png","Non-Color")
    for k,n,c,r,m,q,t0 in (
            ("coat","smoked juniper baked enamel",(.132,.222,.162),.52,.157,.26,A),
            ("steel","latte silver brushed steel",(.532,.452,.354),.42,.86,.321,B),
            ("edge","warm bright parallel gripping lands",(.582,.522,.434),.37,.915,.325,B),
            ("soft","cinnamon fluted grip",(.249,.104,.066),.692,.043,.219,None)):
        m0=bpy.data.materials.new(ID+" "+n);m0.diffuse_color=(*c,1.);m0.use_nodes=True
        f=m0.node_tree;p=f.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=m0.diffuse_color;p.inputs["Roughness"].default_value=r
        p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=q
        if t0 is not None:
            k0=f.nodes.new("ShaderNodeTexImage");k0.image=t0;f.links.new(k0.outputs["Color"],p.inputs["Roughness"])
        C[k]=m0

def mesh(n,g,mat):
    V,Cl,F,U,K=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    uv=d.uv_layers.new(name="H358 satin lengthwise UV")
    for m in mat:d.materials.append(C[m])
    for i,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[i]
        for u,j in zip(U[i],p.loop_indices):uv.data[j].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o)
    o.shape_key_add(name="Basis")
    hi=o.shape_key_add(name=KEY)
    # bmesh usually preserves vertex indices, but map geometrically rather than rely on that.
    VV=np.asarray(V,dtype=np.float32)
    match={tuple(float(x) for x in p):q for p,q in zip(VV,Cl)}
    for i,v in enumerate(d.vertices):
        p=tuple(float(x) for x in v.co)
        q=match.get(p)
        if q is None:
            k=np.argmin(np.sum((VV-p)**2,axis=1));q=Cl[k]
            if np.linalg.norm(VV[k]-p)>1.e-8:raise ValueError("invalid vertex correspondence for press morph")
        hi.data[i].co=q
    return o

def pick(O,key):
    q=[o for n,o in O.items() if key in n]
    if len(q)!=1:raise ValueError(f"missing or duplicate editable element {key}")
    return q[0]

def vertices(o,t):
    Q=o.data.shape_keys
    if not Q or KEY not in Q.key_blocks:raise ValueError(f"the close-align morph was not imported {o.name}")
    b=Q.key_blocks[0].data;C0=Q.key_blocks[KEY].data
    return [o.matrix_world@(p.co.lerp(q.co,t)) for p,q in zip(b,C0)]

def tree(o,t=0.,minx=None):
    v=vertices(o,t)
    f=[tuple(p.vertices) for p in o.data.polygons if minx is None or all(v[k][0]>minx for k in p.vertices)]
    return BVHTree.FromPolygons(v,f)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene;return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=4:raise ValueError("expected only two leaves and two external grips")
    vs=[];rv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=2 or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-16 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"misshapen closed component {n,chi}")
        rv+=len(b.verts)
        vs.extend(tuple(q) for q in vertices(o,0.))
        b.free()
    z=np.ptp(vs,axis=0)*1e3
    if not (93<z[0]<97 and 9.0<z[1]<9.55 and 9.5<z[2]<11.7):
        raise ValueError(f"unexpected narrow sprung profile bounds {z}")
    A=pick(O,UP);B=pick(O,DN);L=pick(O,UO);R=pick(O,DO)
    rows=[];near=[];op=[]
    for a in (0.,.125,.25,.375,.5,.625,.75,.875,1.):
        U=tree(A,a);D=tree(B,a);LU=tree(L,a);LD=tree(R,a)
        if not U.overlap(D) or tree(A,a,-.026).overlap(tree(B,a,-.026)):
            raise ValueError(f"welded heel must remain, free flex strips may not collide {a}")
        if not LU.overlap(U) or not LD.overlap(D) or LU.overlap(LD) or LU.overlap(D) or LD.overlap(U):
            raise ValueError(f"grip hinges or contacts wrong leaf {a}")
        g=[]
        for x in (.0401,.041,.0419,.0428,.04365):
            for y in (-.00138,-.000988,-.000592,-.000196,.000195,.000590,.000988,.001380):
                q=U.ray_cast((x,y,0.),(0.,0.,1.),.010)[0]
                p=D.ray_cast((x,y,0.),(0.,0.,-1.),.010)[0]
                if q is None or p is None or abs(p[2]+q[2])>.000002:
                    raise ValueError(f"close jaw lands not parallel or thin mating point absent {a,x,y,p,q}")
                dx=(q[2]-p[2])*1e3
                if (a==0. and not 4.75<dx<5.18) or (a==1. and not .018<dx<.035):
                    raise ValueError(f"digital press gap out of spec {a,x,y,dx}")
                if a==1.:near.append(dx)
                if a==0.:op.append(dx)
                g.append(dx)
        rows.append([a,min(g),max(g)])
    if any(t[1]<=u[1] for t,u in zip(rows,rows[1:])):raise ValueError("progressive press doesn't narrow continuously")
    # Independent signed front plane measurements from the actual motion-neutral jaws.
    points=[]
    for o,s in ((A,1.),(B,-1.)):
        T=tree(o)
        t=[T.ray_cast((.055,y,s*.00268),(-1.,0.,0.),.017)[0] for y in (-.00155,-.00103,-.00052,0.,.00052,.00103,.00155)]
        if any(q is None for q in t):raise ValueError("the manufactured jaw plane has vanished")
        angles=atan((t[-1][0]-t[0][0])/(t[-1][1]-t[0][1]))*180/pi
        if not 24.6<angles<25.4:raise ValueError(f"jaw is not slant cut {angles}")
        if max(abs(t[3][0]+G*q[1]-q[0]) for q in t)>1.3e-5:raise ValueError("wavy cutting face instead of flat bevel reference")
        points.append(angles)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            mag,ver,n,k,codec=struct.unpack("<4sIIII",f.read(20));j=json.loads(f.read(k))
        if mag!=b"glTF" or ver!=2 or codec!=0x4e4f534a or len(j.get("meshes",[]))!=4 or len(j.get("images",[]))<2:
            raise ValueError("GLB morph or material packing absent")
        for m in j["meshes"]:
            if KEY not in m.get("extras",{}).get("targetNames",[]):raise ValueError("portable target label absent")
            for d in m["primitives"]:
                if not d.get("targets") or "POSITION" not in d["targets"][0] or "TEXCOORD_0" not in d["attributes"]:
                    raise ValueError("portable morph target omitted")
        if any("bufferView" not in f for f in j["images"]):raise ValueError("unpacked roughness")
    return {"format":fmt,"actual_closed_parts":len(O),"welded_vertices":rv,"bounds_mm":np.round(z,6).tolist(),
            "noninterfering_free_spring_poses":len(rows),"poses_fraction_and_jaw_gap_mm":rows,
            "true_jaw_face_rays":len(rows)*80,"measured_front_slant_deg":points,
            "aperture_open_mm":[min(op),max(op)],"near_positional_closed_gap_mm":[min(near),max(near)],
            "scope":"digital travel only; no force, real precision rating, grip, sharpening or usage claims"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1.
    materials(out);O=[mesh(*q) for q in parts()]
    O[0]["scope"]="Original spring-leaf cosmetic brow styling prop; no sharp clippers, treatment, or efficacy claim."
    O[0]["references"]="https://tweezerman.com/products/slant-tweezers-fashion-color-2012-geranium ; https://rubistweezers.com/tweezers-classic-slant/"
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True,export_morph=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(a),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt)
    a=1. if view=="closed" else 0.
    for o in O.values():o.data.shape_keys.key_blocks[KEY].value=a
    bpy.context.view_layer.update()
    cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.093,.074,.058,1.)
    m.inputs["Roughness"].default_value=.890
    m.inputs["Specular IOR Level"].default_value=.189
    floor.location.z=min(v[2] for o in O.values() for v in vertices(o,a))-(.006 if view!="hero" else .00022)
    V={"hero":((.076,-.100,.069),(-.001,0.,.0004),.105,.70,-1.51),
       "tips":((.058,-.026,.020),(.0371,0.,.0002),.027,.80,-1.60),
       "closed":((.058,-.039,.008),(.0382,0.,-.0003),.024,.77,-1.63)}
    P,A,scale,R,E=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    p=sc.world.node_tree.nodes["Background"]
    p.inputs["Strength"].default_value=.186;p.inputs["Color"].default_value=(.245,.216,.174,1.)
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            off=(-.082,-.079,.083) if view=="hero" else (-.028,-.041,.026)
            l.data.energy=10.2 if view=="hero" else 1.93
            l.data.size=.065 if view=="hero" else .025;l.data.size_y=.028 if view=="hero" else .011
            l.data.color=(1.,.903,.818)
        elif l.location.y>0:
            off=(.078,.069,.054) if view=="hero" else (.035,.020,.022)
            l.data.energy=6.4 if view=="hero" else 1.15
            l.data.size=.055 if view=="hero" else .020;l.data.size_y=.032 if view=="hero" else .010
            l.data.color=(.885,.943,1.)
        else:
            off=(.078,-.091,.023) if view=="hero" else (.029,-.027,.009)
            l.data.energy=3.2 if view=="hero" else .76
            l.data.size=.048 if view=="hero" else .023;l.data.size_y=.019 if view=="hero" else .012
        l.location=tuple(x+y for x,y in zip(A,off));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","tips","closed"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
