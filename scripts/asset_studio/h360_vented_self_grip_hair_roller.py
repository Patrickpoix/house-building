"""H360 original unheated self-grip vented roller.

Annie International describes the cold vented roller and Drybar demonstrates
the standalone self-grip class. Original mottled sage barrel, honey two-way
micro-hook tape and softly rounded clay end rims. True stand-alone styling
mandrel with diameter, hollow bore and independent radial openings; there is
no power, heat barrel, nozzle coupling, comb, clip or fitted person.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H360"
NC=14
NR=8
AP=2*pi/NC
Z=.02592
DZ=2*Z/NR
JP=40
HK=8
HC=9
M={}
BASE="perforated sage open drum"
SKIN="vent-matched honey nylon backing"
RIM0="near rounded clay open end rim"
RIM1="far rounded clay open end rim"

def smooth(t):
    p=max(0.,min(1.,float(t)));return p*p*(3.-2.*p)

def rr(z):
    q=z/Z
    return .01875+.00055*q*q+.000240*q**4

def theta(c,u):
    return (c+.5+u*.5)*AP

def zpos(j,v):
    return -Z+(j+.5+v*.5)*DZ

def pos(r,a,z):
    return (r*cos(a),r*sin(a),z)

def stagger(j):
    return .102 if j%2==0 else -.102

def square(t):
    p=cos(t);q=sin(t);n=max(abs(p),abs(q))
    return p/n,q/n

def aperture(t,j,c,sh=1.):
    # Higher power leaves long shallow sides, round shoulders and uniquely
    # staggered openings: an elongated lozenge rather than a grid texture.
    a=cos(t);b=sin(t);E=2.66 if (j%2)==0 else 3.04
    n=(abs(a)**E+abs(b)**E)**(-1./E)
    w=.591+.013*cos(c*AP)
    h=.615+.011*sin((j+.25)*pi/8.)
    return (stagger(j)+w*sh*n*a,.030*sin(c*AP+j*pi)*sh+h*sh*n*b)

def cage(weave=False):
    V,F,U,K=[],[],[],[];D={}
    def make(r,a,z):
        v=pos(r,a,z);k=tuple(round(x,10) for x in v)
        if k not in D:D[k]=len(V);V.append(v)
        return D[k]
    def f0(p,uv,k=0):
        if len(set(p))!=len(p):raise ValueError("collapsed aperture cell")
        F.append(p);U.append(uv);K.append(k)
    P=((0.,0.,1.),(.55,0.,1.),(.92,0.,1.),(1.,-.032,1.),(1.09,-.24,.943),
       (1.10,-.79,.940),(1.,-.988,.996),(.92,-1.,1.),(.55,-1.,1.),(0.,-1.,1.))
    # Same set of edge samples is explicitly wrapped and stitched on both ends.
    Q=[square(k*2*pi/JP) for k in range(JP)]
    L=len(P)
    for j in range(NR):
        for c in range(NC):
            I=[];uv=[]
            for w,r0,sh in P:
                I.append([]);uv.append([])
                for k,(x,y) in enumerate(Q):
                    a,b=aperture(k*2*pi/JP,j,c,sh)
                    u=x*(1.-w)+w*a;v=y*(1.-w)+w*b
                    z=zpos(j,v);a=theta(c,u)
                    r=rr(z)+(.000414 if weave else 0.)+(.000487 if weave else .001193)*r0
                    I[-1].append(make(r,a,z))
                    uv[-1].append(((c+.5+u*.5)/NC,(j+.5+v*.5)/NR))
            for h in range(L-1):
                for a in range(JP):
                    b=(a+1)%JP
                    f0((I[h][a],I[h][b],I[h+1][b],I[h+1][a]),
                       (uv[h][a],uv[h][b],uv[h+1][b],uv[h+1][a]),
                       0 if weave or h<=4 else 1)
            if j in (0,NR-1):
                sg=-1. if j==0 else 1.
                E=[k for k,(_,p) in enumerate(Q) if abs(p-sg)<1e-9]
                E.sort(key=lambda k:Q[k][0])
                for a,b in zip(E,E[1:]):
                    f0((I[0][a],I[0][b],I[-1][b],I[-1][a]),
                       ((uv[0][a][0],.008),(uv[0][b][0],.008),(uv[0][b][0],.016),(uv[0][a][0],.016)),
                       0 if weave else 1)
    return V,F,U,K

def rim(s):
    p=((.02462,.01859),(.02462,.01978),(.02483,.01999),(.0252,.02019),
       (.02583,.02033),(.0264,.02058),(.02748,.02085),(.0295,.02079),
       (.03022,.02049),(.03083,.02010),(.03122,.01972),(.03145,.01914),
       (.03142,.01828),(.03110,.01761),(.03063,.01719),(.02984,.01697),
       (.02881,.01691),(.02773,.01692),(.02666,.0171),(.0260,.01747),
       (.02583,.01792),(.02583,.01832),(.02528,.01842),(.02485,.01847))
    V=[];F=[];U=[];K=[];N=280
    for z,r in p:
        for k in range(N):
            a=k*2*pi/N
            d=.000096*cos(42*a)*smooth((r-.0195)/.00127)*smooth((z-.0265)/.0028)*(1.-smooth((z-.0294)/.0016))
            V.append(pos(r+d,a,s*z))
    for j in range(len(p)):
        v=(j+1)%len(p)
        for a in range(N):
            b=(a+1)%N
            F.append((j*N+a,j*N+b,v*N+b,v*N+a))
            U.append(((a/N,j/len(p)),((a+1)/N,j/len(p)),((a+1)/N,(j+1)/len(p)),(a/N,(j+1)/len(p))))
            K.append(int(12<=j<20))
    return V,F,U,K

def sites():
    rng=np.random.default_rng(2360)
    P=[]
    for j in range(NR):
        for c in range(NC):
            pairs=[]
            # Four tight columns on the gross longitudinal scaffold.
            for h,u in enumerate((.803,.905,1.009,1.115)):
                for k in range(8):
                    v=-.741+.210*k+(.043 if h%2 else 0.)
                    pairs.append((u,v))
            # Three rows along the transverse strip; not across the openings.
            for h,v in enumerate((.786,1.057)):
                for k in range(7):
                    u=-.608+.189*k+(.044 if h%2 else 0.)
                    pairs.append((u,v))
            for k,(u,v) in enumerate(pairs):
                a=theta(c,u+rng.uniform(-.016,.016));z=zpos(j,v+rng.uniform(-.022,.022))
                h=.87+.229*rng.random()
                q=(((j+c+k)%2)*2-1)*(1.0+.27*rng.uniform(-1.,1.))
                if abs(z)<.02411:P.append((j,c,a,z,h,q))
    return P

J=((.000002,-.000075,.000078),(.000002,.000077,.000080),(.000008,.000288,.000075),
   (.000040,.000472,.000073),(.000104,.000620,.000070),(.000201,.000709,.000063),
   (.000304,.000700,.000052),(.000363,.000609,.000039),(.000370,.000522,.000029))

def hooksets():
    groups=[([],[],[],[]) for _ in range(4)]
    for j,c,a,z,s,q in sites():
        g=(j//2)
        V,F,U,K=groups[g]
        outside=np.asarray((cos(a),sin(a),0.))
        wrap=np.asarray((-sin(a),cos(a),0.))
        along=np.asarray((0.,0.,1.))
        tangent=(.38*wrap+q*along);tangent/=np.linalg.norm(tangent)
        sideways=np.cross(tangent,outside)
        O=np.asarray(pos(rr(z)+.000384,a,z));off=len(V)
        wall=[]
        for k,(x,y,r) in enumerate(J):
            dx=.61*(J[min(k+1,HC-1)][0]-J[max(k-1,0)][0])
            dy=J[min(k+1,HC-1)][1]-J[max(k-1,0)][1]
            N=dx*outside-dy*tangent;N/=np.linalg.norm(N)
            pp=O+.61*x*s*tangent+y*s*outside;wall.append(tuple(pp))
            for i in range(HK):
                t=i*2*pi/HK
                V.append(tuple(pp+s*r*(cos(t)*N+sin(t)*sideways)))
        for k in range(HC-1):
            for i in range(HK):
                h=(i+1)%HK
                F.append((off+k*HK+i,off+k*HK+h,off+(k+1)*HK+h,off+(k+1)*HK+i))
                U.append(((i/HK,k/HC),((i+1)/HK,k/HC),((i+1)/HK,(k+1)/HC),(i/HK,(k+1)/HC)))
                K.append(int((c+j)%5==0))
        for k in (0,HC-1):
            p=len(V);V.append(wall[k])
            for i in range(HK):
                h=(i+1)%HK
                F.append((off+k*HK+i,off+k*HK+h,p))
                U.append(tuple((.5+.44*cos(2*pi*t/HK),.5+.44*sin(2*pi*t/HK)) for t in (i,h))+((.5,.5),))
                K.append(int((c+j)%5==0))
    return groups

def parts():
    B=[("H360 "+BASE,cage(False),("sage","inside"),-2*NC*NR),
       ("H360 "+SKIN,cage(True),("canvas",),-2*NC*NR),
       ("H360 "+RIM0,rim(1.),("clay","clay inner"),0),
       ("H360 "+RIM1,rim(-1.),("clay","clay inner"),0)]
    for i,h in enumerate(hooksets(),1):
        B.append((f"H360 hooked nylon zones {i:02d}",h,("hook","paler"),2*len(h[0])//(HC*HK+2)))
    return B

def materials(out):
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1280,dtype=np.float32)[None,:];v=np.linspace(0.,1.,704,dtype=np.float32)[:,None]
    x=.616+.046*np.sin(2*pi*(191*u+213*v))+.056*np.cos(2*pi*(62*u-127*v))+.037*np.cos(2*pi*(113*u+134*v))
    y=.726+.081*np.sin(2*pi*196*u)*np.cos(2*pi*143*v)+.037*np.cos(2*pi*(203*u+159*v))
    d=.90+.074*np.cos(2*pi*140*u)*np.cos(2*pi*160*v)+.04*np.sin(2*pi*(221*u-213*v))
    C=d[...,None]*np.asarray((.255,.130,.061),dtype=np.float32)[None,None,:]
    B=image_from_values(ID+" fog sage molded roughness",x,T/"fog-molded-rough.png","Non-Color")
    A=image_from_values(ID+" dry open woven backing",y,T/"woven-backing-rough.png","Non-Color")
    C=image_from_values(ID+" color woven backing",C,T/"woven-backing-color.png","sRGB")
    for k,n,col,r,t in (("sage","frost sage vent cage",(.131,.204,.154),.56,B),
                         ("inside","shaded sage inner sleeve",(.079,.132,.104),.62,B),
                         ("clay","warm rose clay lips",(.329,.155,.111),.551,B),
                         ("clay inner","deep trim reveal",(.213,.083,.066),.579,B),
                         ("canvas","honey open nylon backing",(.255,.130,.061),.74,A),
                         ("hook","fine amber grip",(.391,.216,.101),.556,None),
                         ("paler","occasionally lighter amber threads",(.436,.264,.137),.575,None)):
        m=bpy.data.materials.new(ID+" "+n);m.use_nodes=True;m.diffuse_color=(*col,1.)
        f=m.node_tree;p=f.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=m.diffuse_color;p.inputs["Roughness"].default_value=r
        p.inputs["Specular IOR Level"].default_value=.226;p.inputs["Metallic"].default_value=.016
        if t is not None:
            q=f.nodes.new("ShaderNodeTexImage");q.image=t;f.links.new(q.outputs["Color"],p.inputs["Roughness"])
        if k=="canvas":
            q=f.nodes.new("ShaderNodeTexImage");q.image=C;f.links.new(q.outputs["Color"],p.inputs["Base Color"])
        M[k]=m

def mesh(n,g,ks,χ):
    v,f,u,k=g;d=bpy.data.meshes.new(n)
    d.from_pydata(v,[],f);d.update()
    uv=d.uv_layers.new(name="H360 wrapped open weave UV")
    for m in ks:d.materials.append(M[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=k[j]
        for i,q in zip(p.loop_indices,u[j]):uv.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);o["shape_euler_hint"]=χ;return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update()
    s=bpy.context.scene;return s,{o.name:o for o in s.objects if o.type=="MESH"}

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def get(O,k):
    q=[o for n,o in O.items() if k in n]
    if len(q)!=1:raise ValueError("component missing or duplicate: "+k)
    return q[0]

def audit(out,fmt):
    s,O=load(out,fmt)
    if len(O)!=8:raise ValueError("only eight original geometry groups may be delivered")
    v=0;vs=[];hk=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
        χ=len(b.verts)-len(b.edges)+len(b.faces);nh=len(b.verts)//(HK*HC+2)
        want=(2*nh if "hooked nylon zones" in n else (-2*NC*NR if n.endswith((BASE,SKIN)) else 0))
        if χ!=want or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-16 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"perforations or loops lost {n,χ,want}")
        if "hooked nylon zones" in n:hk+=nh
        v+=len(b.verts);vs.extend(tuple(o.matrix_world@p.co) for p in o.data.vertices);b.free()
    dm=np.ptp(vs,axis=0)*1e3
    if hk!=len(sites()) or not (41.3<dm[0]<42.15 and 41.3<dm[1]<42.15 and 62.7<dm[2]<63.1):
        raise ValueError(f"unexpected outer size or real hook count {dm,hk}")
    B=tree(get(O,BASE));L=tree(get(O,SKIN))
    R0=tree(get(O,RIM0));R1=tree(get(O,RIM1))
    H=[tree(get(O,f"hooked nylon zones {i:02d}")) for i in range(1,5)]
    if not B.overlap(L) or any(not q.overlap(B) or not q.overlap(L) for q in (R0,R1)):
        raise ValueError("rim, stiff drum or ventilation-matched grip skin is not attached")
    duct=0
    for r in (0.,.004,.008,.0117,.0149,.0161):
        for a in np.linspace(0.,2*pi,32,endpoint=False):
            p=pos(r,a,-.037);d=(0.,0.,1.)
            if any(q.ray_cast(p,d,.074)[0] is not None for q in (B,L,R0,R1)):
                raise ValueError(f"hidden cap or fake core radial {r,a}")
            duct+=1
    holes=0
    for j in range(NR):
        for c in range(NC):
            for du in (-.286,0.,.286):
                for dv in (-.271,0.,.271):
                    a=theta(c,stagger(j)+du);z=zpos(j,dv)
                    p=pos(.022,a,z);d=(-cos(a),-sin(a),0.)
                    if any(q.ray_cast(p,d,.006)[0] is not None for q in (B,L,R0,R1,*H)):
                        raise ValueError(f"slotted core or net has an occluded vent {j,c,du,dv}")
                    holes+=1
    anchors=0;needle=[]
    loc=sites()
    for i,(j,c,a,z,r,q) in enumerate(loc):
        if i%7!=0:continue
        p=pos(.0219,a,z);d=(-cos(a),-sin(a),0.)
        A=L.ray_cast(p,d,.0049)[0]
        if A is None:raise ValueError(f"unsupported hook roots on real outer mesh {j,c,i}")
        B0=H[j//2].ray_cast(p,d,.0049)[0]
        if B0 is None:raise ValueError(f"individual hook not present at real skin attachment {j,c,i}")
        up=sqrt(B0[0]*B0[0]+B0[1]*B0[1])-sqrt(A[0]*A[0]+A[1]*A[1])
        if not .00014<up<.00086:raise ValueError(f"hook subsumed or not actually engaging visually {i,up}")
        anchors+=1;needle.append(up*1e3)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v0,n,q,k=struct.unpack("<4sIIII",f.read(20));J0=json.loads(f.read(q))
        if m!=b"glTF" or v0!=2 or k!=0x4e4f534a or len(J0.get("meshes",[]))!=8 or len(J0.get("images",[]))<3:
            raise ValueError("portable mesh groups or rough/color maps missing")
        if any("bufferView" not in p for p in J0["images"]):raise ValueError("unpacked GLB image")
    return {"format":fmt,"separate_objects":len(O),"welded_vertices":v,"manual_wrapping_only":True,
            "bbox_mm":np.round(dm,6).tolist(),"genuine_radial_ports":NC*NR,"genuine_near_wall_ray_passes":holes,
            "full_axial_bore_rays":duct,"actual_modeled_fiber_hooks":hk,
            "anchored_individual_hook_line_samples":anchors,"radial_hair_grip_sample_height_mm":[min(needle),max(needle)],
            "scope":"unheated mechanical shape only, no air performance, material grip, hair or use test"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1.
    materials(out);p=[mesh(*g) for g in parts()]
    p[0]["scope"]="Original standalone vented hair wrapping barrel. No heater, brush handle, movable hair clip or powered air attachment."
    p[0]["sources"]="https://www.annieinc.com/blogs/from-annie/hair-rollers-rods-guide ; https://www.drybar.com/high-tops-self-grip-rollers"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=p[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(A),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    f=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    f.inputs["Base Color"].default_value=(.056,.040,.028,1.)
    f.inputs["Roughness"].default_value=.891;f.inputs["Specular IOR Level"].default_value=.18
    R0=Matrix.Rotation(.035 if view!="airway" else 1.372,4,"X")
    for o in O.values():o.matrix_world=R0@o.matrix_world
    bpy.context.view_layer.update()
    floor.location.z=min((o.matrix_world@p.co)[2] for o in O.values() for p in o.data.vertices)-.00026
    V={"hero":((.084,-.123,.091),(-.001,.0,.002),.103,.95,-1.64),
       "grip":((.028,-.057,.038),(.0065,-.0132,.0138),.0357,.78,-1.62),
       "airway":((.021,-.153,.034),(.0012,-.0019,.0008),.075,.86,-1.52)}
    P,A,scale,R,exposure=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=exposure
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.181
    w.inputs["Color"].default_value=(.267,.219,.177,1.)
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            off=(-.082,-.083,.114) if view!="grip" else (-.023,-.026,.017)
            l.data.energy=10.8 if view!="grip" else 1.28
            l.data.size=.084 if view!="grip" else .017
            l.data.size_y=.034 if view!="grip" else .009;l.data.color=(1.,.897,.809)
        elif l.location.y>0:
            off=(.079,.070,.073) if view!="grip" else (.031,.029,.021)
            l.data.energy=7.6 if view!="grip" else 1.09
            l.data.size=.074 if view!="grip" else .020
            l.data.size_y=.032 if view!="grip" else .009;l.data.color=(.899,.937,1.)
        else:
            off=(.079,-.081,.032) if view!="grip" else (.025,-.027,.013)
            l.data.energy=3.7 if view!="grip" else .49
            l.data.size=.058 if view!="grip" else .019
            l.data.size_y=.027 if view!="grip" else .008
        l.location=tuple(a+b for a,b in zip(A,off));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","grip","airway"),default="hero")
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
