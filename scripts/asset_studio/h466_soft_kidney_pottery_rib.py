"""H466 / Loam Pebble, an original blunt flexible-polymer kidney rib for smoothing wet pottery.
A broad concave shaping edge, full soft belly, domed molded finger lands and a real elliptical opening.
Category context only: https://mudtools.com/products/polymer-rib-shape-1
No metal edge, cutting function, measured elasticity, or manufacture/safety assertion.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|back|use|edge [width] [samples]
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

ASSET="H466"
BODY="01 Soft molded kiln-ochre pottery kidney rib"
FACE="Warm fired-ochre flexible low-gloss pottery rib"
OWN={BODY:FACE}
CENT=np.asarray([-1.23,-8.62])
CTRL=np.asarray(((-54.05,.92),(-53.17,7.31),(-48.82,12.62),(-42.49,16.14),(-32.19,17.87),
   (-21.22,16.01),(-11.35,12.78),(-1.46,9.67),(8.57,9.80),(18.32,12.59),(28.55,16.24),
   (38.49,18.44),(47.13,17.18),(53.51,12.06),(57.32,5.14),(56.77,-3.53),
   (53.10,-10.95),(46.05,-18.08),(36.91,-24.83),(26.19,-29.18),(13.77,-33.4),
   (-.56,-34.27),(-14.72,-33.21),(-27.54,-30.49),(-37.93,-24.34),(-45.78,-17.81),(-52.28,-8.70)),float)
AZ=np.arange(540,dtype=np.float64)*math.tau/540.
EO=((.045,-1.798),(.113,-1.119),(.285,-.657),(.591,-.326),(.830,-.149),
    (1.126,-.041),(1.310,0.),(1.876,0.),(2.120,-.043),(2.362,-.182),
    (2.646,-.378),(2.910,-.644),(3.143,-1.014))
EI=((3.143,.805),(3.024,.492),(2.767,.270),(2.413,.116),(1.943,.004),
    (1.454,.0),(.993,.076),(.640,.250),(.365,.492),(.143,.742),(.045,.872))
USE=np.asarray([[0.,-1.,0.],[0.,0.,-1.],[1.,0.,0.]])
X0,Z0=67.86,60.45

def periodic_points(Q,n=2592):
    a=np.arange(n,dtype=float)*len(Q)/n
    i=np.floor(a).astype(int);t=np.mod(a,1.)[:,None]
    q0=Q[(i-1)%len(Q)];q1=Q[i%len(Q)];q2=Q[(i+1)%len(Q)];q3=Q[(i+2)%len(Q)]
    return ((1.-t)**3*q0+(3.*t**3-6.*t**2+4.)*q1+(-3.*t**3+3.*t**2+3.*t+1.)*q2+t**3*q3)/6.

def hull():
    P=periodic_points(CTRL);K=P-CENT;U=np.roll(K,-1,axis=0)-K
    A=np.c_[np.cos(AZ),np.sin(AZ)];result=[]
    for v in A:
        d=v[0]*U[:,1]-v[1]*U[:,0]
        with np.errstate(divide="ignore",invalid="ignore"):
            t=(K[:,0]*U[:,1]-K[:,1]*U[:,0])/d
            k=(K[:,0]*v[1]-K[:,1]*v[0])/d
        used=(abs(d)>1.e-12)&(t>0.)&(k>=-1.e-9)&(k<=1.+1.e-9)
        if used.sum()!=1:raise ValueError(f"Rib generating contour is not one continuous star-shaped edge at vector {v}")
        result.append(t[used].min())
    a=AZ-math.radians(-9.5)
    power=2.13
    r=(abs(np.cos(a)/14.93)**power+abs(np.sin(a)/8.56)**power)**(-1./power)
    return A,np.asarray(result),r

class Stitch:
    def __init__(self,mode=1):
        self.mode=mode
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([(.5+x/109.),(.5+y/68.)])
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

def loft(RR,ring=False,mode=1):
    A=Stitch(mode)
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







def molding():
    A,outer,hole=hull();V=[]
    for z,r in EO:V.append(xy(A*(outer+r)[:,None]+CENT,z))
    # Continuous skin with two broad finger-pad depressions and a softly raised palm belly.
    for f in (.937,.863,.780,.681,.587,.488,.386,.291,.203,.127,.055):
        p=A*((1.-f)*(hole+.805)+f*(outer-1.014))[:,None]+CENT
        x=p[:,0];y=p[:,1]
        g=.829*np.exp(-((x+1.8)/35.2)**2-((y+23.2)/12.2)**2)
        g-=.274*np.exp(-((x+17.5)/9.15)**2-((y+19.62)/7.41)**2)
        g-=.228*np.exp(-((x-14.16)/8.63)**2-((y+18.86)/6.19)**2)
        g+=.263*np.exp(-((x-29.2)/10.52)**2-((y+18.42)/9.61)**2)
        z=3.143+g*(math.sin(math.pi*f)**.70)
        V.append(xy(p,z))
    for z,r in EI:V.append(xy(A*(hole+r)[:,None]+CENT,z))
    return loft(V,True)

def parts():
    return {BODY:molding()}

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v






def material_set(out):
    rng=np.random.default_rng(466169)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,22);b=lattice(rng,111);c=lattice(rng,386);d=lattice(rng,17)
    X=(U-.5)*109.;Y=(V-.5)*68.
    gran=np.maximum(0.,.768*b+.93*c-.648)**2
    satin=np.sin(math.tau*(11.*U+.61*a))*np.sin(math.tau*(15.*V+.43*d))*.043
    shade=np.asarray([.451,.190,.075],np.float32)[None,None,:]*(1.+.082*a+.050*b+.047*c-.208*gran+satin)[...,None]
    # A subtler toasted blush in the molded thumb lands, no faux cut geometry.
    paint=.118*np.exp(-((X-3.3)/24.3)**2-((Y+22.1)/11.87)**2)
    shade=shade*(1.-paint[...,None])+paint[...,None]*np.asarray([.314,.109,.049],np.float32)[None,None,:]
    rough=.672+.063*a+.021*b+.023*c+.032*gran
    height=.0067*b+.0074*c-.0104*gran+.004*a
    return {FACE:material(out,FACE,shade,rough,height,110.)}

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Loam Pebble molded UV physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
        o=mesh(n,d,M[FACE])
        o["design intent"]="Rounded polymer pottery rib to smooth and compress clay. No cutting or material elasticity certification."
        o["actual features"]="Single closed shell, real finger aperture and molded concave and convex shaping rims."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m==FACE:
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if len(b.verts)-len(b.edges)+len(b.faces)!=0:raise ValueError("True molded finger aperture lost")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.


def sampled_edge():
    A,O,I=hull()
    return A*O[:,None]+CENT

def upper_y(x,B):
    a=B[:,0];b=np.roll(a,-1);q=B[:,1];v=np.roll(q,-1)
    k=(x>=np.minimum(a,b))&(x<=np.maximum(a,b))&(abs(b-a)>1.e-13)
    if not k.any():return None
    return float(np.max(q[k]+(x-a[k])*(v[k]-q[k])/(b[k]-a[k])))

def mechanics(M):
    P,T=M[BODY];A,O,I=hull()
    inside=[];rim=[];soft=[];width=[];low=[];dome=[]
    def r(j,z,outer=False):
        u=A[j];p=np.r_[CENT+(74.*u if outer else 0.),z]
        q=cast(T,p,np.r_[-u if outer else u,0.],76.)
        if q is None:raise ValueError(f"Missing integral clay rib meridian {j} at {z:.3f}")
        return float(np.linalg.norm(q[:2]-CENT))
    for j in range(0,len(A),9):
        o=r(j,1.611,True);i=r(j,1.611)
        a=r(j,1.322,True);b=r(j,1.849,True)
        if max(abs(o-O[j]),abs(i-I[j]))>.029 or abs(a-b)>.011:
            raise ValueError("Curved clay shaping land is not a true smooth thick lip or the true grip aperture changed")
        p0=r(j,.364,True);p1=r(j,2.653,True)
        rim.extend((o-p0,o-p1));width.append(o-i)
        for k in (.20,.57,.83):
            h=cast(T,np.r_[CENT+I[j]*k*A[j],7.],(0.,0.,-1.),8.)
            if h is not None:raise ValueError("Molded finger opening blocked")
            inside.append(k)
        for g in (.32,.50,.67):
            xy=CENT+(i+g*(o-i))*A[j]
            v=cast(T,np.r_[xy,5.28],(0.,0.,-1.),6.)
            w=cast(T,np.r_[xy,-2.],(0.,0.,1.),7.)
            if v is None or w is None:raise ValueError("Finger lands absent from real rib")
            soft.append(v[2]-w[2]);low.append(w[2]);dome.append(v[2])
    if min(rim)<.32 or max(rim)>.62 or min(width)<5.94 or min(soft)<2.98 or max(soft)<3.54:
        raise ValueError(f"Rib molding geometry invalid rim={min(rim),max(rim)}, land={min(soft),max(soft)}, web={min(width)}")
    if max(dome)-min(dome)<.36 or max(low)-min(low)>.003:raise ValueError("Domed ergonomic top or flat molded base changed")
    return {"true_aperture_clear_rays":len(inside),"radiused_shaping_edge_witnesses":len(rim),
       "smallest_radial_polymer_web_mm":min(width),"broad_grip_land_thickness_mm":(min(soft),max(soft)),
       "top_finger_land_relief_mm":max(dome)-min(dome),"rounded_edge_rebate_mm":(min(rim),max(rim))}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Pottery rib editable inventory changed")
    M={n:inspect(objects[n],g,fmt) for n,g in OWN.items()};E=np.ptp(M[BODY][0],axis=0)
    if not 108.1<E[0]<113.9 or not 50.2<E[1]<55.9 or not 3.60<E[2]<4.21:
        raise ValueError(f"Rib size changed unexpectedly {E}")
    print("H466 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=1,mm=list(E))))

def vessel_profile():
    Z=np.linspace(3.205,114.82,177)
    basis=np.interp(Z,[3.205,5.7,8.3,13.0,20.4,27.9,39.47,54.54,68.9,83.15,95.9,106.5,110.03,114.82],
       [30.7,32.94,36.81,42.79,48.44,52.70,55.45,58.66,58.52,56.70,53.72,50.31,50.87,52.58])
    out=[];edge=sampled_edge()
    for z,r in zip(Z,basis):
        x=z-Z0;u=upper_y(x,edge)
        if u is not None and abs(x)<48.7:
            needed=X0-u-.139
            v=max(0.,min(1.,(29.8-abs(x))/7.4))
            w=v*v*(3.-2.*v)
            s=min(r,needed-.67)
            r=w*needed+(1.-w)*s
        out.append(r)
    return tuple(zip(Z,out))

def slip(Z):
    A=np.linspace(-.391,.338,77);U=np.c_[np.cos(A),np.sin(A)]
    D=Stitch();upper=[];lower=[]
    for q in range(55):
        z=37.9+float(q)*.724
        w=np.interp(z,*np.asarray(Z).T)
        w0=.18*math.sin((z-38.)*.132)+.023*math.cos(3.8*z)
        Q=U*(w+.036+w0*.007);P=U*(w+.011+w0*.003)
        upper.append(xy(Q,z));lower.append(xy(P,z))
    for j in range(len(upper)-1):
        k=j+1;D.join(upper[j],upper[k],False);D.join(lower[j],lower[k],False)
        for p in (0,len(A)-1):
            D.face(upper[j][p],lower[j][p],lower[k][p]);D.face(upper[j][p],lower[k][p],upper[k][p])
    for j in (0,len(upper)-1):D.join(upper[j],lower[j],False)
    return D.data()

def proof():
    clay=solid("Photo only matte warm-gray wheel-shaped clay",(.488,.387,.267),.757)
    polish=solid("Photo only smoother freshly compressed clay patch",(.454,.383,.273),.591)
    base=solid("Photo only simple dark burnished cork rest",(.201,.146,.089),.806)
    O=vessel_profile();Q=np.asarray(O)
    def ring(D):
        a=np.arange(144)*math.tau/144.;return [xy(r*np.c_[np.cos(a),np.sin(a)],z) for z,r in D]
    I=[(10.891,3.26),(11.12,13.42),(11.93,24.51),(13.12,28.28),(15.75,33.64),(17.87,36.42)]
    I.extend((z,r-4.33) for z,r in O if z>19.3)
    mesh("Photo only original wheel-shaped unfired clay form",loft(ring(O)+ring(I[::-1])),clay)
    mesh("Photo only mildly polished wheel-thrown contact patch",slip(O),polish)
    a=np.arange(120)*math.tau/120.
    mesh("Photo only quiet cork table rest",loft([xy(r*np.c_[np.cos(a),np.sin(a)],z) for z,r in
         ((.02,43.33),(.232,46.55),(.823,47.15),(2.791,47.81),(3.172,47.20))]),base)

VIEWS={
 "hero":((.089,-.169,.128),(.001,-.006,.004),.162),
 "back":((-.073,-.143,.119),(.001,.011,.005),.161),
 "use":((.229092,-.274808,.214285),(.019092,-.006808,.066285),.260),
 "edge":((.104,-.142,.057),(.013,-.009,.003),.093)
}

def matrix(R,p):
    return Matrix(tuple(tuple(float(v) for v in t) for t in np.c_[R,np.asarray(p)*.001])+((0.,0.,0.,1.),))

def stage(s,v):
    o=s.objects[BODY]
    if v=="use":
        o.matrix_world=matrix(USE,[X0,0.,Z0])@o.matrix_world
        proof()
    elif v=="back":
        h=float(molding()[0][:,2].max())
        o.matrix_world=matrix(np.diag([1.,-1.,-1.]),[0.,0.,h+.013])@o.matrix_world

def lights(s):
    L=(
      ((-.133,-.153,.232),3.89,.098,.154,(1.,.867,.741),(-.001,-.011,.017)),
      ((.163,-.100,.106),2.26,.061,.111,(.884,.946,1.),(.016,-.006,.018)),
      ((.141,.133,.193),3.68,.096,.151,(1.,.911,.799),(.004,.011,.026)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.109,.132,.122,1.);B["Strength"].default_value=.407
    s.view_settings.exposure=-.220
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.179,.226,.198,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.cycles.max_bounces=8
    s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
