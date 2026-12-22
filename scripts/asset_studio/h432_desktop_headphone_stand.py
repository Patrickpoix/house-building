"""H432 / Juniper: freestanding desktop headphone hanger.
Class reference for weighted base and broad contoured cushion:
https://kantoaudio.com/en-ca/products/h2
Original sculpted cherry and warm mineral stand; headphone prop only in the use photo.
Geometry and clearance study, not a strength or stability certification.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|rear [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ID="H432"
BASE="01 Warm mineral weight surround with underside recess"
MASS="02 Captive hidden desk ballast"
STEM="03 Recurved quartered cherry stem"
HEM="04 Champagne mortise collar"
SHELL="05 Contoured cherry headband saddle"
LINER="06 Saddle gasket"
PAD="07 Broad cushioned silicone headband rest"
TOES=("08 Front right cork isolator","09 Front left cork isolator","10 Rear right cork isolator","11 Rear left cork isolator")
ROCK="Warm oatmeal mineral composite"
IRON="Charcoal dense steel counterweight"
CHERRY="Natural cherry oil with fine wood pores"
BRASS="Muted aged champagne bronze"
OCHRE="Burnt honey satin silicone"
CORK="Graphite warm composite desk pad"
N=16
R=84.3
TOP=286.20
Y0=-1.8
TOE_CENTERS=((49.,-37.2),(-49.,-37.2),(49.,37.2),(-49.,37.2))

def smooth(t):
    q=np.clip(t,0.,1.)
    return q*q*(3.-2.*q)

def rr(w,d,r,x=0.,y=0.,n=N):
    A=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        A.extend(np.c_[x+sx*(w/2-r)+r*np.cos(a),y+sy*(d/2-r)+r*np.sin(a)])
    return np.asarray(A)

def stacks(spec):
    A=[]
    for w,d,r,z,x,y in spec:
        P=rr(w,d,r,x,y);A.append(np.c_[P,np.full(len(P),z)])
    return np.asarray(A)

def slab():
    return stacks(((120.41,92.64,23.67,9.89,0.,0.),(120.41,92.64,23.67,3.34,0.,0.),
       (124.1,96.3,25.46,2.03,0.,0.),(142.30,112.61,30.29,2.03,0.,0.),
       (148.38,118.69,33.16,2.69,0.,0.),(154.71,125.00,36.31,4.79,0.,0.),
       (157.04,127.09,37.33,7.96,0.,0.),(156.24,126.29,36.93,10.98,0.,0.),
       (153.58,123.81,35.8,14.90,0.,0.),(152.43,122.5,35.58,16.58,0.,0.),
       (150.01,120.09,34.42,17.76,0.,0.),(145.11,116.07,32.69,18.23,0.,0.)))

def ballast():
    return stacks(((112.45,86.31,22.71,3.11,0.,0.),(119.61,92.31,25.84,3.58,0.,0.),
       (120.92,93.05,26.44,4.36,0.,0.),(120.92,93.05,26.44,7.70,0.,0.),
       (120.52,92.91,26.19,9.39,0.,0.),(118.31,90.55,25.04,10.18,0.,0.)))

def cork(x,y):
    return stacks(((23.54,14.81,6.67,0.,x,y),(26.10,17.28,7.55,.474,x,y),
       (27.18,18.35,8.37,1.04,x,y),(27.18,18.35,8.37,2.23,x,y),
       (25.95,17.11,7.70,3.12,x,y)))

def collar():
    s=((37.7,34.9,8.47,17.58,0.,18.67),(40.51,37.71,9.96,18.10,0.,18.67),
          (40.97,38.17,10.17,19.23,0.,18.67),(40.76,37.96,9.94,21.30,0.,18.67),
          (36.11,33.19,8.24,22.17,0.,18.67))
    return stacks(s)

def stem():
    d=np.array(((17.6,0.,18.7,33.3,31.29),(23.,0.,19.9,35.3,30.2),
      (39.,-.55,24.3,32.2,27.8),(70.,-2.69,28.05,25.9,24.10),
      (104.,-7.84,30.48,22.4,20.9),(139.,-14.95,31.6,20.16,19.3),
      (174.,-13.6,30.26,18.9,18.67),(206.,-9.58,25.02,18.8,18.71),
      (234.,-4.27,15.45,20.91,19.55),(253.,-.24,7.01,24.81,20.4),
      (266.,1.42,1.74,29.28,23.16),(273.9,.77,-.44,31.04,24.83),
      (278.46,.11,-.81,29.3,23.1)))
    def curve(t,T,V):
        i=max(0,min(len(T)-2,int(np.searchsorted(T,t)-1)))
        a,b=T[i:i+2];u=(t-a)/(b-a)
        slopes=np.gradient(V,T,axis=0)
        x=(((2*u-3)*u*u+1)*V[i]+((-2*u+3)*u*u)*V[i+1]
             +(((u-2)*u+1)*u)*(b-a)*slopes[i]+((u-1)*u*u)*(b-a)*slopes[i+1])
        return x
    T=np.linspace(d[0,0],d[-1,0],128);A=[]
    for z in T:
        x,y,w,h=curve(z,d[:,0],d[:,1:])
        p=rr(w,h,min(w,h)*.38,x,y)
        A.append(np.c_[p,np.full(len(p),z)])
    return np.asarray(A)

def crown(x,y):
    return TOP-(R-np.sqrt(R*R-np.asarray(x)**2))+.952*smooth((np.abs(np.asarray(y)-Y0)-18.6)/8.2)

def underside_grid(w,d,r,height,nx=70,ny=14):
    """Rounded outline sampled by columns with duplicate-free rounded side edges."""
    # At the very ends a straight edge becomes a narrow radius, not a point.
    U=np.linspace(-w/2,w/2,nx);Y=np.linspace(-1.,1.,ny)
    A=[]
    for x in U:
        half=d/2-r+np.sqrt(max(0.,r*r-max(0.,abs(x)-(w/2-r))**2))
        y=Y0+half*Y
        z=crown(x,y)+height
        A.append(np.c_[np.full(len(y),x),y,z])
    return np.asarray(A)

def soft_surface():
    """Laminated silicone: true doubly curved top; structured straight rim."""
    # Boundary loops of each cap are emitted from the same grid to avoid planar fan chords.
    H=underside_grid(82.94,57.93,13.28,-.055)
    L=underside_grid(81.02,56.99,12.30,-1.75)
    def outline(Q):
        return np.r_[Q[:-1,0],Q[-1,:-1],Q[:0:-1,-1],Q[0,:0:-1]]
    C=[outline(L)]
    for u,h in ((.42,-1.26),(.74,-.678),(.91,-.223)):
        p=outline(L)*(1-u)+outline(H)*u
        p[:,2]=crown(p[:,0],p[:,1])+h
        C.append(p)
    C.append(outline(H))
    p=Grid();p.sheet(H);p.sheet(L)
    for A,B in zip(C[:-1],C[1:]):p.join(A,B)
    return p.finish()

class Grid:
    def __init__(self):self.P=[];self.F=[];self.U=[];self.I={}
    def index(self,p):
        v=tuple(round(float(x),7) for x in p)
        if v not in self.I:self.I[v]=len(self.P);self.P.append(v)
        return self.I[v]
    def face(self,p):
        q=tuple(self.index(v) for v in p)
        self.F.append(q);self.U.extend((.5+v[0]/87.,.5+(v[1]-Y0)/62.) for v in p)
    def sheet(self,P):
        u,v=P.shape[:2]
        for i in range(u-1):
            for j in range(v-1):
                self.face((P[i,j],P[i+1,j],P[i+1,j+1]))
                self.face((P[i,j],P[i+1,j+1],P[i,j+1]))
    def join(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def finish(self):return np.asarray(self.P),self.F,self.U

def skin(what):
    # Construct the large curved wooden cap with the same sampled topology,
    # leaving no fake flattened fan in the headband surface underneath the pad.
    if what=="saddle":
        L=underside_grid(74.97,52.17,10.98,-8.76)
        H=underside_grid(81.32,56.94,12.57,-2.66)
        spec=((.36,-7.75),(.72,-6.30),(.95,-4.82),(.99,-3.41))
    else:
        L=underside_grid(81.31,56.96,12.41,-2.91)
        H=underside_grid(81.44,57.36,12.62,-1.56)
        spec=((.43,-2.38),(.77,-1.82))
    def edge(Q):
        return np.r_[Q[:-1,0],Q[-1,:-1],Q[:0:-1,-1],Q[0,:0:-1]]
    C=[edge(L)]
    for u,h in spec:
        p=edge(L)*(1-u)+edge(H)*u;p[:,2]=crown(p[:,0],p[:,1])+h;C.append(p)
    C.append(edge(H));p=Grid();p.sheet(H);p.sheet(L)
    for A,B in zip(C[:-1],C[1:]):p.join(A,B)
    return p.finish()

def arrays(R,uv="default"):
    j,n=R.shape[:2];P=np.r_[R.reshape(-1,3),R[[0,-1]].mean(axis=1)];F=[];U=[]
    def texture(t):
        x,y,z=P[t]
        if uv=="rock":return (.5+x/163.,.5+y/132.)
        return (.5+y/130.,.5+x/158.)
    for i in range(j-1):
        for k in range(n):
            a=(k+1)%n;q=(i*n+k,i*n+a,(i+1)*n+a,(i+1)*n+k)
            F.extend((q[:3],(q[0],q[2],q[3])))
            if uv=="wood":
                u0=i/(j-1);u1=(i+1)/(j-1);v0=k/n;v1=(k+1)/n
                U.extend(((u0,v0),(u0,v1),(u1,v1),(u0,v0),(u1,v1),(u1,v0)))
            else:U.extend(texture(t) for t in (*q[:3],q[0],q[2],q[3]))
    for i in range(n):
        a=(i+1)%n
        for f in ((j*n,a,i),(j*n+1,(j-1)*n+i,(j-1)*n+a)):
            F.append(f);U.extend(texture(t) for t in f)
    return P,F,U

def tube(A,uv="default"):
    j,n=A.shape[:2];R=np.r_[A,A[:1]]
    P,F,U=arrays(R,uv)
    final=[]
    for f in F[:-2*n]:
        final.append(tuple(q%(j*n) for q in f))
    return P[:j*n],final,U[:-6*n]

def minerals(out):
    rng=np.random.default_rng(43215);n=RESOLUTION
    k=(np.arange(n,dtype=np.float32)+.5)/n;u=k[None,:];v=k[:,None]
    q=lattice(rng,21);a=lattice(rng,64);b=lattice(rng,219);f=lattice(rng,663)
    G=np.clip((abs(a+.32*b)-.69)*.31,0.,.38)
    P=np.clip((b+.42*f-.83)*.39,0.,.32)
    mica=np.clip((f+.70*np.cos(math.tau*(87.*u+78.*v))-.71)*.18,0.,.32)
    C=(1.+.047*q+.023*a-.061*G-.078*P+.062*mica)[...,None]*np.array([.629,.532,.408],np.float32)
    M=material(out,ROCK,C,.717+.031*a+.051*G+.038*P-.018*mica,.0073*a-.0119*G-.0084*P+.0022*mica,158.)
    w=lattice(rng,27);s=lattice(rng,133);f=lattice(rng,756)
    k=v+.019*np.cos(math.tau*(.81*u+.291))+.011*np.sin(math.tau*(1.51*u+.26*v))
    g=np.sin(math.tau*(39.*k+.20*w+.097*s))
    p=np.exp(-9.14*abs(np.sin(math.tau*(111.*k+.10*w+.11*s))))*(.68+.32*f)
    W=(1.+.049*w+.028*s+.063*g-.093*p)[...,None]*np.array([.514,.295,.170],np.float32)
    C=material(out,CHERRY,W,.526+.024*w+.017*s+.039*p,.0054*g-.0072*p+.0016*f,259.)
    return M,C

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def mesh(n,data,mat,soft=True):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Bad stand source "+n)
    q.materials.append(mat);q.uv_layers.new(name="Juniper physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def owners():
    return {BASE:ROCK,MASS:IRON,STEM:CHERRY,HEM:BRASS,SHELL:CHERRY,LINER:CORK,PAD:OCHRE,**{n:CORK for n in TOES}}

def assemble(out):
    A,W=minerals(out)
    B=solid(BRASS,(.590,.458,.290),.374,.66);C=solid(IRON,(.131,.150,.141),.516,.72)
    F=solid(CORK,(.195,.179,.145),.791);S=solid(OCHRE,(.500,.283,.143),.674)
    mesh(BASE,arrays(slab(),"rock"),A);mesh(MASS,arrays(ballast()),C)
    mesh(STEM,arrays(stem(),"wood"),W);mesh(HEM,arrays(collar()),B)
    mesh(SHELL,skin("saddle"),W);mesh(LINER,skin("cork"),F);mesh(PAD,soft_surface(),S)
    for n,k in zip(TOES,TOE_CENTERS):mesh(n,arrays(cork(*k)),F)

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def read(o,m,fmt):
    Q=[s.material for s in o.material_slots]
    if len(Q)!=1 or Q[0] is None or Q[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Missing stand UV or material "+o.name)
    if fmt=="blend" and m in (ROCK,CHERRY):
        imgs=[n.image for n in Q[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(imgs)<3 or not all(i.packed_file and min(i.size)>=2048 for i in imgs):raise ValueError("Missing packed finish")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not r.is_manifold for r in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    a=sum(not r.is_manifold or not r.is_contiguous for r in b.edges)
    k=sum(t.calc_area()<1.e-14 for t in b.faces);v=b.calc_volume(signed=True)
    if a or k or v<=0:raise ValueError("Actual part invalid "+str((o.name,a,k,v)))
    P=np.asarray([tuple(q.co) for q in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T,v*1.e9

def hit(T,p,d=(0.,0.,-1.),maxl=360.):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),maxl*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    E=owners();O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(E):raise ValueError("A prop leaked into archives or stand component was lost")
    V={n:read(o,E[n],fmt) for n,o in O.items()}
    P,T,v=V[PAD];Q=np.vstack([V[n][0] for n in TOES]);B,base,vol=V[BASE]
    if not (286.3<P[:,2].max()<287.3 and 156.65<np.ptp(B[:,0])<157.2 and vol>181000.):
        raise ValueError("Wrong weighted hanger scale")
    for n,k in ((BASE,MASS),(BASE,HEM),(HEM,STEM),(STEM,SHELL),(SHELL,LINER),(LINER,PAD),
                  *((n,BASE) for n in TOES)):
        if not V[n][1].overlap(V[k][1]):raise ValueError("Loose actual stand component "+str((n,k)))
    top=[]
    for x in np.linspace(-31.,31.,17):
        for y in (Y0-15.5,Y0-7.,Y0,Y0+7.,Y0+15.5):
            r=hit(T,(x,y,312.))
            if r is None:raise ValueError("A headband pressure surface is missing")
            delta=TOP+.130-(R-math.sqrt(R*R-x*x))-r[2]
            if not .158<delta<.237:raise ValueError("Actual broad support is crowded or uneven "+str((x,y,delta)))
            top.append(delta)
    lip=[]
    for x in np.linspace(-19.,19.,9):
        mid=hit(T,(x,Y0,312.));lo=hit(T,(x,Y0-26.7,312.));hi=hit(T,(x,Y0+26.7,312.))
        if lo is None or hi is None:raise ValueError("Actual rolling stop lips disappeared")
        lift=min(lo[2],hi[2])-mid[2]
        if not .85<lift<1.02:raise ValueError("Missing physical retaining lip")
        lip.append(lift)
    if Q[:,2].min()<-.009 or max(abs(V[n][0][:,2].min()) for n in TOES)>.009:
        raise ValueError("The four anti slip pads are not coplanar")
    for sg in (-1.,1.):
        # Useful empty volume under the resting arc: explicitly test the over-ear prop's envelope.
        for x in (57*sg,70*sg,82*sg):
            for y in (-30.2,3.2,20.):
                if hit(V[STEM][1],(x,y,92.),(0.,0.,1.),120.) is not None:
                    raise ValueError("Cup envelope contacts the real stem")
    report=dict(status="passed",format=fmt,solids=len(O),actual_broad_support_probes=len(top),
      harmless_headband_gauge_gap_mm=[min(top),max(top)],retaining_lip_height_mm=[min(lip),max(lip)],
      foot_count=len(TOES),scope="Soften contact area and preserve ear cup clearance; not a load rating.")
    with (out/("h432-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def arch(t0,t1,d,inner,outer,head_pad=False):
    A=[]
    for z in np.linspace(t0,t1,93):
        width=d*(1.-(.14 if head_pad else .173)*abs(z)/max(abs(t0),abs(t1)))
        rr0=rr(width,outer-inner,min((outer-inner)*.445,width*.28))
        y=Y0+rr0[:,0];r=R+(inner+outer)/2+rr0[:,1]
        A.append(np.c_[r*np.sin(z),y,(TOP-R)+r*np.cos(z)])
    return np.asarray(A)

def ear(s,what):
    W={"case":((60.,85.,16.39,89.25),(63.,90.1,18.4,87.77),(65.8,92.17,20.12,85.36),
       (67.1,93.0,20.61,81.5),(66.79,92.62,20.42,74.32),(63.66,88.2,19.09,70.54),
       (56.1,80.49,17.2,69.2)),
       "medal":((32.80,47.45,13.46,89.04),(33.65,49.51,14.26,89.46),
       (32.61,47.69,13.51,89.68)),
       "pad":((62.3,85.1,17.01,72.08),(64.20,87.34,18.74,70.65),(64.30,87.43,18.81,66.94),
       (62.1,85.2,17.61,60.77),(55.50,77.76,16.71,57.10),
       (37.17,52.1,11.08,57.15),(35.1,49.7,10.38,61.17),
       (40.60,55.3,11.26,70.1))}
    A=[]
    for w,d,r,x in W[what]:
        p=rr(w,d,r,Y0,146.52);A.append(np.c_[np.full(len(p),x*s),p[:,0],p[:,1]])
    return np.asarray(A)

def stage_headphones():
    C=solid("Photo only pale botanical headset plastic",(.420,.478,.391),.544)
    L=solid("Photo only warm gray woven ear foams",(.165,.163,.136),.782)
    B=solid("Photo only honey anodized headset fork",(.571,.488,.315),.398,.587)
    M=solid("Photo only muted sage ear dial accent",(.239,.315,.249),.513,.22)
    mesh("Photo only curved independent headphone strap",arrays(arch(-1.625,1.625,30.7,4.40,8.71)),C)
    mesh("Photo only crowned underside headset cushion",arrays(arch(-.685,.685,32.2,.13,4.77,True)),L)
    for i,s in enumerate((-1.,1.)):
        for n,k,mat in (("matte outer ear instrument","case",C),("recessed satin ear badge","medal",M),
                         ("soft perforated cup envelope","pad",L)):
            mesh("Photo only "+str(i+1)+" "+n,tube(ear(s,k)) if k=="pad" else arrays(ear(s,k)),mat)
        q=stacks(((11.4,26.1,4.24,176.2,s*84.4,Y0),(11.1,28.9,4.86,182.2,s*87.0,Y0),
              (10.9,23.6,5.06,190.7,s*89.4,Y0),(9.5,20.9,4.70,199.31,s*88.7,Y0),
              (8.66,18.4,4.01,202.20,s*87.2,Y0)))
        mesh("Photo only "+str(i+1)+" soft arc hinge and yoke",arrays(q),B)
    # The independently measured mesh-to-mesh central gap is 0.187–0.194 mm.
    # Move only the photo assembly by 0.178 mm to sit it just above the crown.
    for o in bpy.context.scene.objects:
        if o.name.startswith("Photo only "):o.location.z-=.000178

def lamps(sc):
    L=(
       ((-.480,-.218,.574),12.9,.205,.151,(1.,.869,.754),(0.,0.,.128)),
       ((.412,-.362,.332),6.35,.147,.165,(.877,.931,1.),(0.,.008,.136)),
       ((.325,.544,.422),8.07,.163,.164,(1.,.932,.824),(0.,.002,.142)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    V=sc.world.node_tree.nodes["Background"].inputs
    V["Color"].default_value=(.118,.131,.143,1.);V["Strength"].default_value=.38
    sc.view_settings.exposure=-.18
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.192,.229,.211,1.)

def render(out,fmt,view,w="1920",spp="64"):
    V={"hero":((.292,-.409,.325),(-.003,.008,.141),.556),
       "detail":((.181,-.260,.365),(0.,.003,.253),.212),
       "use":((.228,-.456,.309),(0.,.003,.145),.567),
       "rear":((.275,.407,.307),(0.,.012,.138),.556)}
    p,t,s=V[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,fmt)
    if view=="use":stage_headphones()
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    lamps(sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
