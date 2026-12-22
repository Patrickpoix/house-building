"""H333 warm gathered polymer-net bath pouf, not a solid soap pouch.
Primary visual refs: EcoTools Delicate EcoPouf and EcoNet 2-in-1 EcoPouf.
Original interleaving scrunched tubular-style bights, truly open diamond net,
compressed centre band and woven hanging ribbon. No health/hygiene/load claims.
"""
from math import cos,pi,sin,sqrt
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

ID="H333"
COUNT=19
M={}
N0=8

def span(i):
    return 17+i%4,27+(2*i)%5

def parameters(i):
    rng=np.random.default_rng(333319+i)
    z=1.-2.*(i+.48)/COUNT
    phi=pi*(3.-sqrt(5.))*i+rng.uniform(-.20,.20)
    d=np.array((sqrt(1.-z*z)*cos(phi),sqrt(1.-z*z)*sin(phi),z))
    d=d+rng.normal(0.,.069,3);d/=np.linalg.norm(d)
    E=np.cross(np.array((0.,0.,1.)),d);E/=np.linalg.norm(E)
    F=np.cross(d,E)
    phi=rng.uniform(-pi,pi)
    a=cos(phi)*E+sin(phi)*F;b=-sin(phi)*E+cos(phi)*F
    offset=rng.uniform(-.0013,.0014,3)+np.array((-.00117,.00075,-.00036))
    width=rng.uniform(.0221,.0382)
    reach=rng.uniform(.042,.0546)+(0.0025 if i in (1,5,14) else 0.)
    bend=rng.uniform(.010,.0179)
    roll=rng.uniform(.32,.74)
    return d,a,b,offset,width,reach,bend,roll,rng.uniform(-pi,pi,4)

PARAM=[parameters(i) for i in range(COUNT)]

def pow0(x,p):
    return max(0.,x)**p

def profile(i,u,v):
    # Two sheet legs of each ruffle share one continuous curved bight.
    d,a,b,O,W,L,H,T,(p1,p2,p3,p4)=PARAM[i]
    u=min(1.,max(0.,u));v=min(1.,max(0.,v))
    k=2*v-1.; s=max(0.,sin(pi*u));c=cos(pi*u)
    ru=pow0(s,.69)
    # Outer hem has compound off-axis curls and an irregular unequal scallop;
    # the root corners stay narrow at a genuine captured centre waist.
    j1=.0036*sin(2.5*pi*k+p1+5.1*u)+.0018*sin(5.1*pi*k+p2+2.3*u)
    j2=.0046*cos(2.1*pi*u+3.7*k+p3)+.0022*sin(4.4*pi*u+6.5*k+p4)
    reach=.00495+L*ru*(.935+.10*k+.063*cos(3.4*k+p1))+(j1+j2)*pow0(s,1.12)
    width=(.00345+W*pow0(s,.63))*(1.+.065*cos(2*pi*u+p2)*k)
    shift=(.0036+.0068*s)*c+.00485*pow0(s,.87)*sin(5*u+p2)
    Z=H*c*pow0(s,.53)+k*.0162*pow0(s,.89)*sin(2*pi*u+p3)
    Z+=.0045*pow0(s,1.25)*(sin(2.4*pi*k+3*u+p4)+.34*cos(5.0*pi*k-p2))
    Z+=T*.0053*k*k*sin(5.1*u+p1)*pow0(s,.58)
    # Deliberate asymmetric broad form with no spherical support or shell.
    p=O+reach*d+(shift+k*width)*a+Z*b
    p[2]=p[2]*(.87+.017*sin(3.2*k+p2))
    p[1]*=.966
    return p

def normal(i,u,v):
    e=profile(i,u+.00012,v)-profile(i,u-.00012,v)
    f=profile(i,u,v+.00012)-profile(i,u,v-.00012)
    n=np.cross(e,f);return n/np.linalg.norm(n)

def node(i,a,b,J,K):
    # Staggered rhombi with rounded corners and subtle rippling pitch.
    u=a/J;v=b/K
    return (u+(.22*cos(pi*b)+.095*sin(3*pi*v+i*.58+2*pi*u))*sin(pi*u)/J,
            v+(.255*cos(pi*a)+.085*cos(4*pi*u+1.1*i-3*v))*sin(pi*v)/K)

def cell(i,a,b,J,K):
    R=[np.asarray(node(i,u,v,J,K)) for u,v in ((a,b),(a+1,b),(a+1,b+1),(a,b+1))]
    C=sum(R)/4.
    Q=[(q0+q1)*.5 if k else q0 for q0,q1 in zip(R,R[1:]+R[:1]) for k in range(2)]
    # Physical lattice strand width: UV sites create true perforations in the
    # two thin skins; it is not opacity cutout or a bumped transparent sheet.
    thickness=.832+.025*sin(.49*a+.81*b+.39*i)
    H=[C+(q-C)*(thickness if j%2 else thickness-.047) for j,q in enumerate(Q)]
    return Q,H,C

def net(i):
    J,K=span(i)
    V=[];F=[];ix={};surf={}
    def at(q,sg):
        k=(round(q[0],10),round(q[1],10),sg)
        if k in ix:return ix[k]
        u,v=q
        thickness=(.000112+.000032*cos(4*pi*u+3*pi*v+i*.873))
        key=k[:2]
        if key not in surf:surf[key]=(profile(i,u,v),normal(i,u,v))
        base,norm=surf[key]
        p=base+sg*thickness*.50*norm
        ix[k]=len(V);V.append(tuple(p))
        return ix[k]
    def quad(A,B,C,D,flip=False):
        F.append((A,B,C,D) if not flip else (B,A,D,C))
    def check_boundary(a,b,k):
        return (b==0 and k in (0,1)) or (a==J-1 and k in (2,3)) or (b==K-1 and k in (4,5)) or (a==0 and k in (6,7))
    for a in range(J):
        for b in range(K):
            q,h,C=cell(i,a,b,J,K)
            A=[[at(x,sg) for x in q] for sg in (1,-1)]
            B=[[at(x,sg) for x in h] for sg in (1,-1)]
            for k in range(N0):
                l=(k+1)%N0
                # Front/back skins around the inner open cell; its narrow top
                # and bottom rims connect. Adjacent cell boundaries weld.
                quad(A[0][k],A[0][l],B[0][l],B[0][k])
                quad(A[1][k],A[1][l],B[1][l],B[1][k],True)
                quad(B[0][k],B[0][l],B[1][l],B[1][k])
                if check_boundary(a,b,k):
                    quad(A[0][k],A[0][l],A[1][l],A[1][k],True)
    return V,F

def loft(rings,closed=False):
    N=len(rings[0]);K=len(rings);v=[tuple(p) for r in rings for p in r]
    f=[(i*N+j,i*N+(j+1)%N,((i+1)%K)*N+(j+1)%N,((i+1)%K)*N+j)
        for i in range(K if closed else K-1) for j in range(N)]
    if not closed:f.extend((tuple(reversed(range(N))),tuple(range((K-1)*N,K*N))))
    return v,f

def curve(Q,n=11):
    P=np.asarray(Q);out=[]
    for i in range(len(P)):
        a,b,c,d=(P[(i+k)%len(P)] for k in (-1,0,1,2))
        for t in np.arange(n)/n:
            out.append((2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)/2.)
    return np.array(out)

def frames(P):
    tang=np.roll(P,-1,0)-np.roll(P,1,0);tang/=np.linalg.norm(tang,axis=1)[:,None]
    A=np.empty_like(P);a0=np.array((0.,1.,0.));a0-=tang[0]*np.dot(a0,tang[0]);A[0]=a0/np.linalg.norm(a0)
    for i in range(1,len(A)):
        d=A[i-1]-tang[i]*np.dot(A[i-1],tang[i]);A[i]=d/np.linalg.norm(d)
    d=A[-1]-tang[0]*np.dot(A[-1],tang[0]);d/=np.linalg.norm(d)
    dv=np.arctan2(np.dot(np.cross(d,A[0]),tang[0]),np.dot(d,A[0]))
    s=np.linspace(0.,dv,len(A))[:,None]
    A=A*np.cos(s)+np.cross(tang,A)*np.sin(s)
    return A,np.cross(tang,A)

def ribbon_axis():
    return curve(((-.0035,-.0041,-.0036),(-.0042,-.0043,.009),(-.0082,-.0068,.031),
        (-.0133,-.0155,.0523),(-.0208,-.0203,.0715),(-.0274,-.0217,.096),
        (-.0211,-.0186,.1181),(-.0083,-.0163,.1258),(.0048,-.0139,.1189),
        (.0124,-.0126,.1031),(.0121,-.0137,.0828),(.0076,-.0141,.0623),
        (.0032,-.0099,.0438),(.0028,-.0066,.0251),(.0043,-.0039,.0063),
        (.0037,-.0034,-.0055),(-.00093,-.0039,-.0068)),14)

def ribbon():
    P=ribbon_axis();A,B=frames(P)
    r=[]
    st=np.arange(len(P))/len(P)
    F=.00242+.00130*np.clip((P[:,2]-.015)/.055,0.,1.)
    V=.00045+.00010*np.sin(2*pi*5*st)
    # Flattened soft tape with eight-sided small rolled edge corners.
    section=((.99,0.),(.91,.64),(.78,1.),(-.78,1.),(-.91,.64),(-.99,0.),
            (-.91,-.64),(-.78,-1.),(.78,-1.),(.91,-.64))
    ang=.18*np.sin(2*pi*st+.5)+.14*np.sin(6*pi*st)
    A,B=A*np.cos(ang)[:,None]+B*np.sin(ang)[:,None],B*np.cos(ang)[:,None]-A*np.sin(ang)[:,None]
    for i,p in enumerate(P):
        r.append([p+F[i]*x*A[i]+V[i]*y*B[i] for x,y in section])
    return loft(r,True)

def waist():
    a=np.arange(144)*2*pi/144.
    return loft([[(r*cos(k),1.56*(Y+.00072*sin(2*k+.2)+.00039*cos(5*k)),
                        (r+.00039*cos(3*k+.4))*sin(k)-.0010)
                  for k in a] for r,Y in ((.00620,-.0049),(.00715,-.00631),(.00894,-.00636),
                (.00978,-.00530),(.01026,-.0038),(.01031,.00316),(.00936,.00478),
                (.00869,.00526),(.00732,.00494),(.00653,.0040))],True)

def tie():
    P=curve(((-.0103,-.0052,.0031),(-.0105,-.0064,-.0024),(-.0088,-.0069,-.0061),
             (-.0056,-.0058,-.0057),(-.0060,-.0046,-.0011),(-.0078,-.0045,.0028)),12)
    A,B=frames(P)
    return loft([[p+.00117*(a*cos(t)+b*sin(t)) for j in range(13) for t in (j*2*pi/13,)]
                for p,a,b in zip(P,A,B)],True)

def parts():
    kinds=("pink","peach","heart")
    return [(ID+f" fabric open diamond net continuous doubled bight {i+1:02d}",net(i),kinds[(i*7+i//4)%3])
            for i in range(COUNT)]+[(ID+" flattened woven drying ribbon",ribbon(),"strap"),
            (ID+" enclosed compressed net centre wrap",waist(),"bind"),
            (ID+" binding finishing interloop",tie(),"bind")]

def materials(out):
    for k,n,c,r in (
       ("pink","burnt apricot semi satin polymer mesh",(.457,.212,.146),.58),
       ("peach","warm pale peach polymer mesh",(.559,.300,.213),.56),
       ("heart","soft clay shaded polymer mesh",(.388,.179,.118),.57),
       ("strap","dark mulberry muted woven tape",(.166,.080,.083),.76),
       ("bind","deep burnt flax centre binding",(.287,.165,.120),.77)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=.29
        p.inputs["Sheen Weight"].default_value=.20 if k in ("strap","bind") else .13
        M[k]=q
    T=out/"textures";T.mkdir()
    U=np.linspace(0.,1.,1024,dtype=np.float32)[None,:];V=U.T
    S=np.sin(2*pi*(169*U+132*V))*np.sin(2*pi*(119*U-214*V))
    G=np.sin(2*pi*(321*U+407*V))*np.cos(2*pi*(412*U-238*V))
    im=image_from_values(ID+" polymer continuous roughness",.58+.037*S+.023*G,T/"bath-net-light-scatter.png","Non-Color")
    tm=image_from_values(ID+" ribbon and cotton wrap microstructure",.76+.052*S+.028*G,T/"loop-weave-rough.png","Non-Color")
    for k in M:
        nt=M[k].node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=tm if k in ("strap","bind") else im
        nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();d.materials.append(M[k]);uv=d.uv_layers.new(name="Physical strands developed surface")
    for p in d.polygons:
        p.use_smooth=True
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.505+x/.158+.28*z*p.normal.x,.41+y/.167+.81*z*p.normal.y)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*a) for a in parts()]
    O[0]["scope"]="A bath net puff for scene use, never a solid sphere or a soap holder. Separate genuinely open 3D sheets, compressed tied core, solid textile ribbon."
    O[0]["reference"]="EcoTools Delicate EcoPouf and EcoNet 2-in-1 product photos. Original fold positions, directional curvature, open lattice and palette; no external logos or geometry."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        r=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
        print(ID+" "+fmt+" "+json.dumps(r),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    D={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(D)!=COUNT+3:raise ValueError(f"different number of exposed ruffles or ties {len(D)}")
    return sc,D

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0;holes=0;cap=0;charts=[]
    D=lambda term:next(o for n,o in obs.items() if term in n)
    B=tree(D("centre wrap"));R=tree(D("drying ribbon"))
    if not R.overlap(B):raise ValueError("drying tape not physically captured in tie")
    ns=[]
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.0e-8)
        if not o.data.uv_layers.active or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-15 for f in bm.faces) or bm.calc_volume(signed=True)<=0:
            raise ValueError(f"open or degenerate thick-net component {n}")
        nv+=len(bm.verts)
        if "doubled bight" in n:
            # For one connected closed net on a disk, genus equals actual pore
            # count. Euler char also catches silently collapsed filaments.
            i=int(n[-2:])-1;J,K=span(i)
            chi=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if chi!=2-2*J*K:raise ValueError(f"actual mesh topological pore count changed {n} {chi}")
            holes+=J*K
            ns.extend(tuple(o.matrix_world @ v.co) for v in o.data.vertices)
            A=tree(o);cap+=bool(A.overlap(B))
            for a,b in ((3,3),(5,K-5),(J//2,K//2),(J-5,5),(J-4,K-4)):
                q,h,C=cell(i,a,b,J,K)
                p=profile(i,*C);d=normal(i,*C)
                # Local cast is only one cell deep; touching folds beyond this
                # measurement distance do not turn real open mesh into a sheet.
                if A.ray_cast(p+.00032*d,-d,.00064)[0] is not None:
                    raise ValueError(f"actual ruffle hole centre obstructed {i,a,b}")
                S=(q[1]+q[1]*2.+h[1])*.25
                Wp=profile(i,*S);Wd=normal(i,*S)
                if A.ray_cast(Wp+.00046*Wd,-Wd,.00092)[0] is None:
                    raise ValueError(f"mesh web lost beside the tested aperture {i,a,b}")
                charts.append((i,a,b))
        bm.free()
    if cap!=COUNT:raise ValueError(f"physical wrap no longer catches every ruffle root {cap}")
    whole=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(whole,axis=0)*1e3
    ds=np.ptp(np.array(ns),axis=0)*1e3
    if not (106.<ds[0]<155. and 104.<ds[1]<150. and 87.<ds[2]<130. and 168.<dim[2]<210.):
        raise ValueError(f"puff/net or total loop dimensions implausible {ds,dim}")
    eye=0
    for x,z in ((-.007,.102),(-.010,.092),(-.001,.104),(-.002,.081),(.002,.091)):
        if R.ray_cast((x,-.042,z),(0.,1.,0.),.057)[0] is not None:
            raise ValueError("actual ribbon hanging eye blocked")
        eye+=1
    if fmt=="glb":
        f=out/(ID+".glb")
        with f.open("rb") as fp:
            magic,v,n,w,k=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or v!=2 or n!=f.stat().st_size:raise ValueError("bad GLB")
            D=json.loads(fp.read(w))
        if len(D.get("images",[]))!=2 or any("bufferView" not in i for i in D["images"]):
            raise ValueError("nylon and woven tape portable finishes not present")
    return dict(format=fmt,world_dimensions_mm=dim.round(4).tolist(),ruffle_envelope_mm=ds.round(4).tolist(),
        actual_editable_meshes=len(obs),welded_vertices=nv,actual_euler_confirmed_open_pores=holes,
        sampled_open_mesh_rays_and_adjacent_actual_webs=len(charts),net_bights_physically_captured_by_wrap=cap,
        actual_open_hanging_eye_rays=eye,actual_tape_captured_in_waist=True)

def fixture():
    P=ribbon_axis();x,y,z=P[np.argmax(P[:,2])]
    m=bpy.data.materials.new("Temporary hand-aged brass shoulder hook");m.use_nodes=True
    q=m.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(.267,.157,.073,1.)
    q.inputs["Metallic"].default_value=.59;q.inputs["Roughness"].default_value=.49
    for i,(y0,r,L) in enumerate(((.019,.0038,.090),(-.025,.0048,.0045),(.065,.0126,.0055))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=L,
            location=(x,y0,z+.074-.0043),rotation=(pi/2,0.,0.))
        o=bpy.context.object;o.name="Temporary hanging display peg "+str(i);o.data.materials.append(m)
        b=o.modifiers.new("Temporary turned chamfer","BEVEL");b.width=.0005;b.segments=3

def render(out,fmt,view,px,spp):
    p=out/f"{fmt}-{view}-{px}.png"
    if p.exists():raise FileExistsError(p)
    sc,obs=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    q=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.046,.034,.031,1.)
    q.inputs["Roughness"].default_value=.93;q.inputs["Specular IOR Level"].default_value=.24
    if view=="hanging":
        T=Matrix.Translation((0.,0.,.074))
        for o in obs.values():o.matrix_world=T@o.matrix_world
        floor.rotation_euler=(pi/2,0.,0.);floor.location=(0.,.066,0.)
        q.inputs["Base Color"].default_value=(.070,.079,.071,1.)
        fixture()
    else:
        floor.location.z=min((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)-.00032
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-2.04 if view=="weave" else -1.78
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.12
    w.inputs["Color"].default_value=(.221,.204,.185,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.189,-.183,.199) if view!="weave" else (-.099,-.107,.074)
            o.data.energy=15.8 if view!="weave" else 4.5
            o.data.size=.152;o.data.size_y=.058;o.data.color=(1.,.938,.87)
        elif o.location.y>0:
            o.location=(.119,.114,.174) if view!="hanging" else (.167,-.024,.238)
            o.data.energy=7.9 if view!="weave" else 3.0
            o.data.size=.122;o.data.size_y=.045;o.data.color=(.865,.920,1.)
        else:
            o.location=(.171,-.168,.102);o.data.energy=3.1 if view!="weave" else .73
            o.data.size=.121;o.data.size_y=.081
        orient(o,(0.,0.,.079 if view=="hanging" else .012))
    C={"hero":((.188,-.350,.176),(0.,0.,.034),.220,.98),
       "weave":((.084,-.203,.128),(.016,-.031,.018),.075,.81),
       "hanging":((.136,-.352,.204),(0.,0.,.115),.234,1.04)}
    pos,aim,s,a=C[view];cam.location=pos;orient(cam,aim)
    cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*a);sc.cycles.samples=spp
    if view=="weave":
        sc.cycles.adaptive_threshold=.004;sc.cycles.use_denoising=False
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","weave","hanging"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    p0=a.project.resolve()
    if not (p0/"DOT_TASK.md").is_file():p.error("pass the actual local project root")
    out=p0/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
