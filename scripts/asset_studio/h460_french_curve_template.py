"""H460 / Swell, an original, rigid French curve for changing-radius drafting spans.
Transparent tea-tinted body, actual open interior tracing path, and double-beveled undercut inking edges.
Category context only: https://www.staedtler.com/intl/en/products/technical-drawing-instruments/rulers-set-squares/mars-571-french-curves-571-40-wp/
https://westcottbrand.com/products/westcott-french-curve-template-set-of-8-fc-parent
Not an adjustable compass, fixed-radius guide, precision metrology instrument, or manufacturing drawing.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|top|use|edge [width] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H460"
BODY="01 Clear tea-tinted changing-radius French curve"
CHIPS=("02 First fine arc registration ink","03 Second fine arc registration ink","04 Third fine arc registration ink")
ROWS=tuple(f"{5+j:02d} Fine registration tick" for j in range(9))
GLAZE="Transparent warm amber resin with polished tracing edge"
INK="Matte deep olive original registration print"
OWN={BODY:GLAZE,**{n:INK for n in (*CHIPS,*ROWS)}}
CENTER=np.asarray([15.84,-3.42])
OP=np.asarray((79,82,80,73,65,58,52,47,49,57,69,87,111,129,133,126,107,87,70,61,62,62,55,39,30,28,34,48,67,78),float)
IP=np.asarray((50,54,55,50,45,38,32,28,29,36,47,63,78,87,89,84,66,51,43,41,44,45,35.6,22.4,16.8,13.33,15.5,19.57,31,43),float)
LAY_OUT=((3.218,-.296),(3.141,-.127),(2.998,-.037),(2.733,.0),(1.469,.0),(1.141,-.124),
         (.920,-.332),(.749,-.575),(.556,-.810),(.340,-1.117),(.122,-1.508),(.040,-1.781),(.022,-1.981))
LAY_IN=((.022,1.938),(.040,1.757),(.122,1.468),(.340,1.073),(.556,.780),(.749,.544),(.920,.320),
        (1.141,.131),(1.469,.0),(2.733,.0),(2.998,.036),(3.141,.119),(3.218,.286))
AN=np.arange(720,dtype=np.float64)*math.tau/720.

def periodic(P,t):
    a=np.mod(t,math.tau)*len(P)/math.tau
    i=np.asarray(np.floor(a),dtype=np.int32);s=np.mod(a,1.)
    q0=P[(i-1)%len(P)];q1=P[i%len(P)];q2=P[(i+1)%len(P)];q3=P[(i+2)%len(P)]
    return ((1.-s)**3*q0+(3.*s**3-6.*s**2+4.)*q1+(-3.*s**3+3.*s**2+3.*s+1.)*q2+s**3*q3)/6.

def path(t,outer=True,delta=0.):
    r=periodic(OP if outer else IP,t)+delta
    a=np.asarray([np.cos(t),np.sin(t)]).T
    return CENTER+a*np.asarray(r)[...,None]

def band(t,outer=True,delta=0.):
    ep=.000016
    q=path(t,outer,delta)
    v=path(t+ep,outer,delta)-path(t-ep,outer,delta)
    v=v/np.linalg.norm(v,axis=-1)[...,None]
    return q,np.asarray([v[...,1],-v[...,0]]).T

class Stitch:
    def __init__(self):
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/269.,.5+y/170.])
        self.F.append(ix)
    def join(self,A,B,loop=True):
        for i in range(len(A) if loop else len(A)-1):
            j=(i+1)%len(A);self.face(A[i],A[j],B[j]);self.face(A[i],B[j],B[i])
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face(c,A[i],A[(i+1)%len(A)])
    def data(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);U=np.asarray(self.U).reshape(-1,3,2)
        E={};adj=[[] for _ in F]
        for i,(a,b,c) in enumerate(F):
            for j,k in ((a,b),(b,c),(c,a)):
                q=(min(j,k),max(j,k))
                if q not in E:E[q]=(i,j<k)
                else:
                    if E[q] is None:raise ValueError("Source edge shared by three faces")
                    l,p=E[q];v=p==(j<k);E[q]=None
                    adj[i].append((l,v));adj[l].append((i,v))
        if any(a is not None for a in E.values()):raise ValueError("Source shell has boundary")
        state={0:False};todo=[0]
        for i in todo:
            for j,t in adj[i]:
                s=state[i]^t
                if j in state:
                    if state[j]!=s:raise ValueError("Nonorientable source part")
                else:state[j]=s;todo.append(j)
        if len(todo)!=len(F):raise ValueError("Source component disconnected")
        k=np.array([state[i] for i in range(len(F))])
        F[k]=F[k][:,[0,2,1]];U[k]=U[k][:,[0,2,1],:]
        A=P[F];vol=np.einsum('ij,ij->i',A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(vol)<1.e-8:raise ValueError("Zero authored body volume")
        if vol<0.:F=F[:,[0,2,1]];U=U[:,[0,2,1],:]
        return P,F.tolist(),U.reshape(-1,2)

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]

def loft(RR,ring=False):
    A=Stitch()
    for a,b in zip(RR[:-1],RR[1:]):A.join(a,b)
    if ring:A.join(RR[-1],RR[0])
    else:A.cap(RR[0]);A.cap(RR[-1])
    return A.data()


def rr(w,h,r):
    q=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,18)
        q.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(q)

def place_rr(w,h,r,z,x=0.,y=0.):
    p=rr(w,h,r)+[x,y]
    return xy(p,z)

def box(x,y,z0,z1,w,h,r):
    k=min(.81,(z1-z0)*.20)
    return loft([place_rr(w*a,h*a,r*a,z,x,y) for z,a in (
            (z0,.976),(z0+k,1.),(z1-k,1.),(z1,.981))])



def body():
    return loft([xy(path(AN,True,off),z) for z,off in LAY_OUT]+
                [xy(path(AN,False,off),z) for z,off in LAY_IN],True)

def tape(Q,z0,z1,width):
    A=np.asarray(Q,dtype=float);v=np.gradient(A,axis=0);t=np.c_[-v[:,1],v[:,0]]
    t/=np.linalg.norm(t,axis=1)[:,None]
    h=np.broadcast_to(np.asarray(width),len(A))*.5
    a=xy(A-h[:,None]*t,z0);b=xy(A+h[:,None]*t,z0)
    c=xy(A-h[:,None]*t,z1);d=xy(A+h[:,None]*t,z1)
    D=Stitch()
    for i in range(len(A)-1):
        j=i+1
        for P,Q in ((a,b),(c,d),(a,c),(b,d)):
            D.face(P[i],P[j],Q[j]);D.face(P[i],Q[j],Q[i])
    for i in (0,len(A)-1):
        D.face(a[i],b[i],d[i]);D.face(a[i],d[i],c[i])
    return D.data()

ANG_MARK=((.095,.427,True),(1.50,1.94,False),(3.77,4.43,True))

def parts():
    S={BODY:body()}
    for j,(a,b,e) in enumerate(ANG_MARK):
        q=path(np.linspace(a,b,101),e,-6.57 if e else 6.87)
        S[CHIPS[j]]=tape(q,3.218,3.251,.289)
        for k,t in enumerate(np.linspace(a+.032,b-.032,3)):
            p,n=band(t,e,-6.57 if e else 6.87)
            u=(p+n*.027,p+n*(2.37 if j!=1 else -2.37))
            S[ROWS[3*j+k]]=tape(u,3.218,3.254,.258)
    return S

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v


def material_set(out):
    rng=np.random.default_rng(460092);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,23);b=lattice(rng,123);c=lattice(rng,367);d=lattice(rng,45)
    flow=np.sin(math.tau*(7.5*U+1.9*V+.081*d))
    C=np.asarray([.667,.392,.161],np.float32)[None,None,:]*(1.+.024*a+.012*b+.021*flow)[...,None]
    M=material(out,GLAZE,C,.156+.021*a+.014*b,.0004*b+.00061*c+.00028*a,216.)
    p=M.node_tree.nodes["Principled BSDF"].inputs
    p["Transmission Weight"].default_value=.792;p["IOR"].default_value=1.463
    p["Specular IOR Level"].default_value=.453
    return {GLAZE:M,INK:solid(INK,(.091,.114,.071),.687)}

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Swell authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n==BODY
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r


def build(out):
    D=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in D.items():
        o=mesh(n,d,M[OWN[n]])
        o["design intent"]="Rigid drawing template for transitioning curved spans, with undercut inking lips and real aperture."
        if n==BODY:o["transparent optics"]="Approximate amber transmission, not an optical qualification."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m==GLAZE:
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m==GLAZE:
        p=next(n for n in mats[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        if p.inputs["Transmission Weight"].default_value<.70:raise ValueError("Clear resin became opaque")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name==BODY and len(b.verts)-len(b.edges)+len(b.faces)!=0:
        raise ValueError("Curved through-aperture lost its geometry")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    P,T=M[BODY];depth=[];width=[];rings=[];passage=0
    def r(a,z,out):
        c,s=math.cos(a),math.sin(a);d=np.asarray([c,s,0.])
        p=np.r_[CENTER,z]+(169.*d if out else 0.)
        h=cast(T,p,-d if out else d,171.)
        if h is None:raise ValueError(f"Missing tracing radius z={z} angle={a}")
        return float(np.linalg.norm(h[:2]-CENTER))
    for a in np.linspace(0.,math.tau,72,endpoint=False):
        O=r(a,2.118,True);I=r(a,2.118,False)
        Op=r(a,1.663,True);Ip=r(a,1.663,False)
        Ol=r(a,.115,True);Il=r(a,.115,False)
        Ou=r(a,3.105,True);Iu=r(a,3.105,False)
        width.append(O-I);depth.append((O-Ol,Il-I))
        rings.append((O-Ou,Iu-I))
        if abs(O-periodic(OP,a))>.023 or abs(I-periodic(IP,a))>.023:
            raise ValueError("The authored variable trace border was replaced")
        if max(abs(O-Op),abs(I-Ip))>.022:raise ValueError("Guide does not have a straight wall at functional contact")
        d=np.asarray([math.cos(a),math.sin(a)])
        for rr in (I-.4,.80*I):
            if cast(T,np.r_[CENTER+rr*d,4.2],(0.,0.,-1.),4.5) is not None:raise ValueError("Real internal aperture is obstructed")
            passage+=1
        if cast(T,np.r_[CENTER+(.51*O+.49*I)*d,4.2],(0.,0.,-1.),4.5) is None:
            raise ValueError("Guide web is missing")
    if not 1.46<min(v for q in depth for v in q)<1.56 or not .082<min(v for q in rings for v in q)<.172:
        raise ValueError("Undercut or polished upper bevel missing")
    if min(width)<12.8:raise ValueError("Guide web or tracing wall is too thin")
    for n in (*CHIPS,*ROWS):
        A=M[n][0];q=A[np.argmax(A[:,2]),:2]
        h=cast(T,np.r_[q,5.],(0.,0.,-1.),4.)
        if h is None or abs(h[2]-3.218)>.002:raise ValueError("Registration print is not on actual top face")
    return {"real_aperture_clear_rays":passage,"other_tracing_witnesses":72*9,"smallest_web_mm":min(width),
       "perimeter_inking_relief_mm":(min(v for q in depth for v in q),max(v for q in depth for v in q)),
       "polished_upper_bevel_mm":(min(v for q in rings for v in q),max(v for q in rings for v in q)),
       "registered_stamp_elements":len(M)-1}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable French curve parts changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    Q=np.concatenate([d[0] for d in M.values()]);E=np.ptp(Q,axis=0)
    if not 196.<E[0]<216. or not 113.<E[1]<133. or abs(E[2]-3.232)>.018:raise ValueError(f"Wrong drawing curve dimensions {E}")
    print("H460 actual "+fmt+" "+json.dumps(dict(mechanics(M),mm=list(E),parts=len(M))))

PAPER=.692
EDGE_ANGLE=4.25

def pen(M,G,B):
    p,n=band(EDGE_ANGLE,True,0.)
    u=np.r_[n,0.];v=np.asarray([-n[1],n[0],0.])
    angle=math.radians(33.5);c,s=math.cos(angle),math.sin(angle)
    d=c*u+[0.,0.,s];h=-s*u+[0.,0.,c]
    origin=np.r_[p+n*.454,PAPER+.118]
    an=np.arange(80)*math.tau/80.;co=np.cos(an)[:,None];si=np.sin(an)[:,None]
    def spindle(seq):
        return loft([origin+x*d+r*(co*v+si*h) for x,r in seq])
    mesh("Photo only tiny rounded felt liner tip",spindle(((0.,.134),(.28,.223),(1.34,.455),(2.55,.622),(3.49,.671))),B)
    mesh("Photo only subdued liner tapered shoulder",spindle(((3.505,.671),(4.26,1.391),(5.35,2.073),
       (7.57,2.97),(9.95,3.89),(13.30,4.41))),G)
    mesh("Photo only original lean linen-gray liner barrel",spindle(((13.32,4.40),(13.77,4.63),
       (20.,4.66),(34.8,4.61),(52.2,4.57),(67.3,4.50),(74.92,4.13),(77.4,3.61))),M)

def proof(with_pen=True):
    S=solid("Photo only warm pale oat drafting sheet",(.630,.548,.410),.857)
    K=solid("Photo only wet graphite-gray flexible curve trace",(.109,.131,.110),.726)
    L=solid("Photo only fine faint gray-gold layout trim",(.414,.349,.232),.822)
    M=solid("Photo only warm blue-gray fine liner barrel",(.182,.220,.190),.614)
    G=solid("Photo only dark cedar gray liner shoulder",(.088,.097,.073),.634)
    B=solid("Photo only unsharp bullet tip felt",(.074,.077,.070),.714)
    mesh("Photo only real drafting sheet",box(-1.1,-3.8,.012,PAPER,233.5,151.9,5.32),S)
    a=np.linspace(3.61,4.63,219)
    q,n=band(a,True);mesh("Photo only changing radius outside line",tape(q+.389*n,PAPER+.003,PAPER+.019,.385),K)
    a=np.linspace(.19,1.87,241)
    q,n=band(a,False);mesh("Photo only changing radius inside line",tape(q-.388*n,PAPER+.003,PAPER+.021,.359),K)
    a=np.linspace(1.93,2.82,163)
    q,n=band(a,False);mesh("Photo only secondary faint tangent construction",
         tape(q-(.69+.08*np.sin(a*4.7))[:,None]*n,PAPER+.003,PAPER+.017,.197),L)
    for j,t in enumerate((3.89,4.13,4.37,4.56)):
        p,n=band(t);q=(p+n*1.84,p+n*5.23)
        mesh(f"Photo only endpoint rose-gray perpendicular witness {j}",tape(q,PAPER+.003,PAPER+.019,.181),L)
    if with_pen:pen(M,G,B)

VIEWS={
 "hero":((.139,-.303,.360),(-.009,-.006,.004),.308),
 "top":((-.020717,-.019462,.304981),(-.009717,.006538,.002981),.292),
 "use":((.163658,-.260659,.384106),(.002658,-.009659,.009106),.368),
 "edge":((.091,-.156,.078),(.005,-.047,.002),.148)
}

def stage(s,view):
    if view not in ("use","edge"):return
    T=Matrix.Translation((0.,0.,PAPER*.001))
    for n in OWN:
        o=s.objects[n];o.matrix_world=T@o.matrix_world
    proof(view=="use")

def lights(s,view):
    L=(
      ((-.205,-.216,.348),8.41,.144,.215,(1.,.842,.687),(-.018,-.007,.013)),
      ((.241,-.096,.143),4.32,.077,.125,(.875,.945,1.),(.028,-.002,.014)),
      ((.135,.222,.287),8.27,.124,.234,(1.,.891,.758),(.003,-.001,.010)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.102,.125,.123,1.);B["Strength"].default_value=.414
    s.view_settings.exposure=-.229
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.189,.231,.212,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.cycles.max_bounces=9;s.cycles.transmission_bounces=9
    s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
