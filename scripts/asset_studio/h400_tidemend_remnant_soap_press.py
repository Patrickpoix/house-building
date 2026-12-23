"""H400 / Tidemend. Original remnant soap screw press as an editable asset.

A removable oval metal chamber collects existing soap ends; an actual threaded
hand spindle moves a non-turning plate. A removable perforated floor drains
through an open lower bore into a separate shallow receptacle. No ingredient,
hygiene, pressure, locking-force, or real processing guarantee.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H400"
REFS=("https://www.soappresser.com/products/soappresser",
      "https://www.soappresser.com/pages/about-us",
      "https://soapcycling.org/wp-content/uploads/2022/05/Guide_to_Soap_Recycling_ASHS_Compressed.pdf#page=18",
      "https://patents.google.com/patent/US4035122")
VIEWS=("hero","load","press","eject","drains","thread","rear","parts")
Y0=-8.9
RX=38.52;RY=26.31
PF=4.20;ROOT=4.49;CREST=1.26;CLEAR=.28
DOWN=-31.15;RAM0=77.60
DATUM=95.13
CH="01 Removable drawn oval chamber with real ledge and open bore"
GRID="02 Removable bronze perforated eight-window ejector floor"
BOWL="03 Independent small recessed ceramic drainage cup"
RAM="04 Oval nonrotating stepped full-face press plate"
SCREW="05 Real continuous round-root screw spindle helix"
NUT="06 Real internally matched bronze stator nut"
KNOB="07 Shaped oiled alder T-handle"
SLEEVE="08 Captured bronze swiveling press plate journal"
SADDLE="09 Fixed central annular frame saddle"
MOUNT="10 Continuous low catch-cup support ring"
CAP="11 Turned captive collar above hand bar"
FRAME=("12 Left curved rear powder coated upright","13 Right curved rear powder coated upright")
RAMGROUP={RAM,SLEEVE}
HANDLE={SCREW,KNOB,CAP}
ANNULAR={CH,NUT,SLEEVE,SADDLE,MOUNT}
GENUS={GRID:-14}
PARTS={CH,GRID,BOWL,RAM,SCREW,NUT,KNOB,SLEEVE,SADDLE,MOUNT,CAP,*FRAME,
       "14 Left top shoulder beam","15 Right top shoulder beam","16 Rear connecting brace","17 Solid ground formation",
       "18 Left removable chamber grasp tab","19 Right removable chamber grasp tab",
       "20 Left lower cheek fastener","21 Right lower cheek fastener","22 Left upper flush fastener",
       "23 Right upper flush fastener","24 Back inset material stamp blank",
       "25 Left lower ring braced saddle","26 Right lower ring braced saddle",
       *[f"Ground engineered foot {j}" for j in range(4)]}
EXPECTED=len(PARTS)

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=VIEWS,default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep asset in local Studio")
    return a



def outward(n,V,F,U):
    # Establish one coherent orientation per closed component, then use its
    # signed tetrahedral sum after the world-axis/reflection mapping.
    # Reverse corresponding UV loops as well; there is no normal-only fix.
    edges={};adj=[[] for _ in F]
    for i,q in enumerate(F):
        for a,b in zip(q,q[1:]+q[:1]):
            if a==b:raise ValueError("collapsed face edge "+n)
            e=(min(a,b),max(a,b))
            edges.setdefault(e,[]).append((i,a<b))
    for p in edges.values():
        if len(p)!=2:raise ValueError("nonmanifold generator edge "+n)
        (i,a),(j,b)=p
        adj[i].append((j,a==b));adj[j].append((i,a==b))
    A=np.asarray(V,dtype=np.float64);flags={}
    for i in range(len(F)):
        if i in flags:continue
        flags[i]=False;queue=[i]
        for j in queue:
            for k,swap in adj[j]:
                wanted=bool(flags[j]^swap)
                if k not in flags:flags[k]=wanted;queue.append(k)
                elif flags[k]!=wanted:raise ValueError("nonorientable generator "+n)
        start=A[F[i][0]];vol0=[]
        for j in queue:
            p=A[list(F[j])]-start
            a,b=np.cross(p[1:-1],p[2:]),p[0]
            vol0.append(float(np.sum(a@b))*(-1. if flags[j] else 1.))
        vol=math.fsum(vol0)
        if abs(vol)<1.e-6:raise ValueError("zero oriented generator volume "+n)
        if vol<0.:
            for j in queue:flags[j]=not flags[j]
    return ([tuple(q[::-1] if flags[i] else q) for i,q in enumerate(F)],
            [tuple(q[::-1] if flags[i] else q) for i,q in enumerate(U)])

def faces_to_uv(V,F,s=113.):
    out=[]
    for q in F:
        a=np.asarray([V[k] for k in q]);b=np.sum(np.cross(a,np.roll(a,-1,axis=0)),axis=0)
        # Seam-free face islands; choose a physical-size projection with nonzero area.
        if abs(b[2])>=max(abs(b[0]),abs(b[1])):i,j=0,1
        elif abs(b[1])>abs(b[0]):i,j=0,2
        else:i,j=1,2
        out.append(tuple((.5+float(a0[i])/s,.5+float(a0[j])/s) for a0 in a))
    return out
def mesh(c,n,V,F,m,uv=None,smooth=False,flags=None):
    # Orient the independent press parts and all drain passages as closed
    # solids before handing them to either native exporter.
    U=faces_to_uv(V,F) if uv is None else uv
    Q,U=outward(n,V,F,U)
    me=bpy.data.meshes.new(n+" / mm authored editable")
    me.from_pydata([tuple(float(t)*.001 for t in p) for p in V],[],Q);me.update()
    for mm in (m if flags is not None else (m,)):me.materials.append(mm)
    L=me.uv_layers.new(name="UVMap")
    for p,W in zip(me.polygons,U,strict=True):
        for i,w in zip(p.loop_indices,W,strict=True):L.data[i].uv=w
        p.use_smooth=bool(smooth and len(p.vertices)==4)
        if flags is not None:p.material_index=int(flags[p.index])
    o=bpy.data.objects.new(n,me);c.objects.link(o)
    return o




def ease(x):
    x=max(0.,min(1.,float(x)));return x*x*(3.-2.*x)
def norm(v):
    a=np.asarray(v,dtype=float);return a/max(1.e-14,float(np.linalg.norm(a)))
def oval(t,s=1.):
    return (RX*s*math.cos(t),Y0+RY*s*math.sin(t))
def ring_coords(z,r,t,fit="oval"):
    a=r(t) if callable(r) else r
    if fit=="oval":x,y=oval(t,a)
    elif fit=="tray":x=65.32*a*math.cos(t);y=-1.31+41.26*a*math.sin(t)
    else:x,y=a*math.cos(t),Y0+a*math.sin(t)
    return (x,y,z)
def closed_loft(c,n,V0,m,closed=True,smooth=True):
    P=np.asarray(V0,dtype=float);J,K,_=P.shape;V=P.reshape(-1,3).tolist();F=[];U=[]
    E=np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=2).mean(axis=1)
    S=np.r_[0.,np.cumsum(E[:J if closed else J-1])]
    for j in range(J if closed else J-1):
        q=(j+1)%J
        for k in range(K):
            t=(k+1)%K
            F.append((j*K+k,j*K+t,q*K+t,q*K+k))
            U.append(((k/K,S[j]/S[-1]),((k+1)/K,S[j]/S[-1]),((k+1)/K,S[j+1]/S[-1]),(k/K,S[j+1]/S[-1])))
    if not closed:
        for j in (0,J-1):
            a=len(V);V.append(tuple(P[j].mean(axis=0)));B=[]
            for i in range(K):B.append((a,j*K+i,j*K+(i+1)%K))
            F.extend(B);U.extend(faces_to_uv(V,B))
    return mesh(c,n,V,F,m,U,smooth=smooth)
def rz(c,n,A,m,fit="oval",closed=True,N=84):
    return closed_loft(c,n,[[ring_coords(z,r,t,fit) for t in np.arange(N)*math.tau/N] for z,r in A],m,closed)
def bb(c,n,x,y,z,r,m):
    V,F,U=blank(rounded(*x,*y,r),flat(z[0]),flat(z[1]))
    return mesh(c,n,V,F,m,U)
def roundbolt(c,n,x,y,z0,z1,r,m):
    A=[(z0,r*.85),(z0+.32,r),(z1-.31,r),(z1,r*.83)]
    B=[[(x+k*math.cos(t),y+k*math.sin(t),z) for t in np.arange(40)*math.tau/40] for z,k in A]
    return closed_loft(c,n,B,m,False)
def curve(P,N=12):
    A=np.asarray(P,dtype=float);Q=[]
    for i,(a,b) in enumerate(zip(A,A[1:])):
        d=.5*(b-A[max(0,i-1)]);e=.5*(A[min(len(A)-1,i+2)]-a)
        for t in np.linspace(0.,1.,N,endpoint=False):
            w=t*t*(3.-2.*t);Q.append((1.-w)*a+w*b+(t*t*t-2.*t*t+t)*d+(t*t*t-t*t)*e)
    return np.asarray(Q+[A[-1]])
def tube(c,n,A,r,m,N=24):
    A=np.asarray(A,dtype=float);G=[]
    D=[norm(A[1]-A[0])]+[norm(b-a) for a,b in zip(A[:-2],A[2:])]+[norm(A[-1]-A[-2])]
    B=np.array((1.,0.,0.)) if abs(D[0][0])<.87 else np.array((0.,0.,1.))
    for j,(d,p) in enumerate(zip(D,A,strict=True)):
        B=norm(B-(B@d)*d);C=np.cross(d,B)
        a=float(r[j] if hasattr(r,"__len__") else r)
        G.append([tuple(p+a*(B*math.cos(t)+C*math.sin(t))) for t in np.arange(N)*math.tau/N])
    return closed_loft(c,n,G,m,False)
def grid(c,m):
    N=96;V=[];Br=[];T=[];Z0=26.31;Z1=31.02
    # A full planar annulus-in-grid triangulation, deleting only eight
    # separated cells of six arc segments and then bridging every aperture
    # between the two physical metal surfaces. One editable manifold disc.
    r=(.137,.234,.355,.649,.748,.879,.969,.984)
    for z in (Z0,Z1):
        V.extend([(0.,Y0,z)])
        for s in r:
            V.extend([(*oval(t,s),z) for t in np.arange(N)*math.tau/N])
    I=1+N*len(r)
    for i in range(N):Br.append((0,1+i,1+(i+1)%N))
    for a in range(len(r)-1):
        for i in range(N):
            if a in (2,3) and (i%12 in (2,3,4,5,6,7)):continue
            j=(i+1)%N;k=1+a*N;v=1+(a+1)*N
            Br.append((k+i,v+i,v+j,k+j))
    E={}
    for f in Br:
        for a,b in zip(f,f[1:]+f[:1]):
            p=(min(a,b),max(a,b));E[p]=E.get(p,0)+1
    F=list(Br)+[tuple(i+I for i in f) for f in Br]
    F.extend((a,b,b+I,a+I) for (a,b),v in E.items() if v==1)
    S=sorted(set(i for f in F for i in f));Q={i:j for j,i in enumerate(S)}
    W=[V[i] for i in S]
    return mesh(c,GRID,W,[tuple(Q[i] for i in f) for f in F],m,smooth=False)
def phase(t,z):
    x=(z-DATUM)/PF-t/math.tau
    a=abs((x+.5)%1.-.5)
    return (1.-ease((a-.166)/.208))
def sh(z,t):
    u=ease((z-95.03)/2.41)*ease((164.61-z)/2.01)
    return ROOT+CREST*u*phase(t,z)
def mate(z,t):return ROOT+CLEAR+CREST*phase(t,z)
def spindle(c,M):
    sage,ceram,metal,bronze,wood,soft=M
    A=[(82.94,3.24),(83.31,3.57),(84.94,3.57),(85.25,2.88),(92.56,2.88),
       (93.31,4.16),(94.69,ROOT)]
    A.extend((float(z),lambda t,q=float(z):sh(q,t)) for z in np.linspace(95.03,164.61,290))
    A.extend(((165.14,4.47),(168.27,4.47),(168.91,3.92)))
    rz(c,SCREW,A,metal,"circle",False,72)
    zf=np.linspace(115.70,126.07,48)
    A=[(113.41,10.3),(113.87,10.71),(123.54,10.71),(124.61,12.62),(125.36,13.04),
       (127.14,13.04),(127.62,12.52),(127.62,6.32),(126.39,6.11)]
    A.extend((float(z),lambda t,q=float(z):mate(q,t)) for z in reversed(zf))
    A.extend(((114.62,6.13),(113.41,6.41)))
    rz(c,NUT,A,bronze,"circle",True,72)
    rz(c,SLEEVE,[(83.34,7.14),(83.74,7.88),(90.75,7.88),(92.66,6.94),
                 (92.66,3.40),(92.14,3.13),(85.35,3.13),(84.92,3.84),
                 (83.34,3.84)],bronze,"circle")
    A=[(RAM0,.924,"oval"),(RAM0+.71,.972,"oval"),(RAM0+2.01,.983,"oval"),
       (RAM0+4.72,.983,"oval"),(RAM0+6.32,.966,"oval"),(RAM0+6.83,.843,"oval"),
       (RAM0+6.90,.232,"oval"),(84.50,4.44,"circle"),(84.28,4.19,"circle"),
       (82.73,4.19,"circle"),(82.37,3.91,"circle")]
    closed_loft(c,RAM,[[ring_coords(z,r,t,k) for t in np.arange(84)*math.tau/84] for z,r,k in A],metal,False)
    A=[(-43.1,4.65),(-42.1,6.17),(-39.70,7.29),(-33.8,7.65),(-24.5,7.15),
       (-13.2,6.25),(13.2,6.25),(24.5,7.15),(33.8,7.65),(39.70,7.29),
       (42.1,6.17),(43.1,4.65)]
    closed_loft(c,KNOB,[[(x,Y0+r*math.cos(t),170.73+.884*r*math.sin(t))
                           for t in np.arange(64)*math.tau/64] for x,r in A],wood,False)
    rz(c,CAP,[(165.55,6.40),(166.05,8.76),(175.46,8.76),(176.84,8.11),(177.47,6.86)],bronze,"circle",False)
def chamber(c,M):
    sage,ceram,metal,bronze,wood,soft=M
    rz(c,CH,[(23.44,1.026),(24.11,1.051),(27.90,1.050),(28.78,1.098),
              (32.97,1.107),(60.51,1.082),(64.93,1.094),(66.71,1.137),
              (68.29,1.142),(69.01,1.100),(69.02,1.021),(68.22,1.003),
              (65.30,1.),(26.25,1.),(26.25,.930),(25.60,.903),
              (24.21,.903),(23.44,.929)],metal)
    grid(c,bronze)
    for j,s in enumerate((-1,1)):
        x=40.1*s
        X=sorted((x,x+s*15.77))
        bb(c,("18 Left removable chamber grasp tab","19 Right removable chamber grasp tab")[j],
            (X[0],X[1]),(Y0-10.4,Y0+10.4),(57.67,65.28),4.81,wood)
    A=[(3.49,.726),(4.02,.811),(6.18,.919),(12.71,1.002),(16.91,1.036),
       (19.68,1.036),(20.30,1.019),(20.47,.973),(18.77,.956),
       (13.31,.925),(8.44,.858),(7.99,.780),(7.92,.579)]
    rz(c,BOWL,[(z+2.97,r) for z,r in A],ceram,"tray",False)
    rz(c,MOUNT,[(20.44,1.126),(21.37,1.162),(25.38,1.162),(28.34,1.153),
                 (28.82,1.133),(28.82,1.108),(28.22,1.077),(27.79,1.058),
                 (23.44,1.058),(23.44,.951),(23.15,.943),(20.44,.924)],sage)
def chassis(c,M):
    sage,ceram,metal,bronze,wood,soft=M
    bb(c,"17 Solid ground formation",(-71.,71.),(-55.,55.),(2.76,6.46),19.1,sage)
    for j,(x,y) in enumerate(((-52.3,-36.1),(52.3,-36.1),(-52.3,36.1),(52.3,36.1))):
        bb(c,f"Ground engineered foot {j}",(x-9.56,x+9.56),(y-7.86,y+7.86),(0.,3.86),5.9,soft)
    for j,s in enumerate((-1,1)):
        P=curve([(s*56.5,33.0,5.58),(s*56.2,29.1,29.1),(s*62.7,24.2,72.3),
                 (s*60.2,17.2,112.8),(s*56.6,8.2,124.39)],11)
        tube(c,FRAME[j],P,7.44,sage,N=32)
        n=("25 Left lower ring braced saddle","26 Right lower ring braced saddle")[j]
        tube(c,n,curve([(s*43.3,-4.4,23.61),(s*47.,4.3,24.6),(s*51.3,14.68,27.9),
                        (s*55.7,24.31,31.61),(s*56.1,28.89,33.05)],9),4.85,sage)
        a,b=sorted((s*18.42,s*57.3))
        bb(c,("14 Left top shoulder beam","15 Right top shoulder beam")[j],
              (a,b),(-16.8,15.92),(116.61,128.47),6.4,sage)
        roundbolt(c,("20 Left lower cheek fastener","21 Right lower cheek fastener")[j],
                  s*56.5,33.0,11.90,13.68,5.27,bronze)
        roundbolt(c,("22 Left upper flush fastener","23 Right upper flush fastener")[j],
                  s*54.0,3.8,127.85,129.42,3.77,bronze)
    tube(c,"16 Rear connecting brace",curve([(-58.,28.28,35.1),(-38.,31.31,32.7),
           (0.,33.24,31.7),(38.,31.31,32.7),(58.,28.28,35.1)]),4.47,sage)
    bb(c,"24 Back inset material stamp blank",(-12.,12.),(35.61,38.91),(29.35,34.23),1.12,bronze)
    rz(c,SADDLE,[(114.49,18.3),(115.76,20.3),(123.5,20.3),(125.42,18.73),(125.41,13.40),
                 (124.61,13.25),(123.72,11.59),(123.50,10.97),
                 (115.49,10.97),(114.49,11.50)],sage,"circle")
def product(c,M):
    chassis(c,M);chamber(c,M);spindle(c,M)


def pbr(N,k):
    rng=np.random.default_rng(183844+k*32951);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,8,N);b=lattice(rng,39,N);c=lattice(rng,118,N);d=lattice(rng,216,N)
    if k==0:
        G=.049*a+.041*b+.059*c+.046*d;C=(.420,.490,.355);h=.191*G
    elif k==1:
        G=.079*a+.042*b+.069*c+.028*d-.069*np.maximum(0.,c-.22);C=(.667,.456,.293);h=.139*G
    elif k==2:
        z=np.sin(math.tau*(111.*Y+.038*c+.082*b))
        G=.026*a+.034*b+.037*c+.023*d+.046*z;C=(.538,.537,.508);h=.129*G
    else:
        v=math.tau*(58.*X+.244*a+.087*b+.09*np.cos(math.tau*(Y*1.18+X*3.98)))
        G=.073*a+.064*b+.049*c+.029*d-.191*np.maximum(0.,np.cos(v))**9
        C=(.676,.467,.269);h=.202*G
    dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.954+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H400_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H400 Tidemend "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.439
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m



def materials(out):
    a=mapped(out,"H400 deep sage ceramic powder coated formed support",.561,(.420,.490,.355),0)
    b=mapped(out,"H400 burnt honey terra cotta catcher glazed inside",.483,(.667,.456,.293),1)
    c=mapped(out,"H400 carefully brushed stainless working chamber",.414,(.538,.537,.508),2)
    d=mat("H400 warm muted bronze physical threads and fixings",.475,(.484,.274,.133),.562)[0]
    e=mapped(out,"H400 honey warm oiled alder lateral handle",.527,(.676,.467,.269),3)
    f=mat("H400 dark warm silicone support surface",.864,(.150,.164,.133),0.)[0]
    c.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.59
    return a,b,c,d,e,f

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H400 Tidemend • original remnant soap screw press",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original reusable remnant-press geometry, actual draining floor, pitched spindle, protected receiver and removable drainage tray. Dry geometric archival object only. No soap-making instructions or operation rating."
    product(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=65.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None

def hit(ray,n,p,d,L):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("actual surface missing for "+n+" at "+str(p))
    return np.asarray(q)
def comp(name,a,b,e):
    if abs(a-b)>e:raise ValueError(f"{name}: {a:.8f}, expected {b:.8f} ± {e:.8f} mm")
def rp(t,z,r=0.):
    return (r*math.cos(t),Y0+r*math.sin(t),z)
def cast_r(ray,n,t,z):
    D=(math.cos(t),math.sin(t),0.);V=np.array(rp(t,z))
    return float(np.linalg.norm(hit(ray,n,V,D,19.)-V))
def proof(W,ray):
    widths=[];ports=[];seat=[]
    for j in range(8):
        t=(j*12+4.5)*math.tau/96
        u=(j*12+10.0)*math.tau/96
        x,y=oval(t,.536);a=oval(u,.539)
        if ray(GRID,(x,y,35.5),(0.,0.,-1.),18.) is not None or ray(CH,(x,y,35.5),(0.,0.,-1.),18.) is not None:
            raise ValueError("drain aperture must actually reach open lower chamber")
        z=hit(ray,BOWL,(x,y,20.0),(0.,0.,-1.),17.)[2]
        if not 10.85<z<11.61:raise ValueError("water has nowhere physically below to reach the separate dry bowl")
        k=hit(ray,GRID,(*a,36.91),(0.,0.,-1.),15.)[2]
        comp("real neighboring plate web",k,31.02,.002);ports.append(z)
    for X in (-35.82,35.82):
        D=hit(ray,GRID,(X,Y0,24.51),(0.,0.,1.),8.)
        comp("actual radiused eject floor lowest contact",D[2],26.31,.0017)
    a=hit(ray,CH,(*oval(0.,.9605),23.54),(0.,0.,1.),7.)
    comp("the lower edge of the open mould supports the plate",a[2],26.25,.007)
    for n,k,Z in ((CH,MOUNT,(24.57,26.21,27.69,28.52)),(NUT,SADDLE,(116.91,120.69,123.23,124.61,125.27))):
        for z in Z:
            for t in (.189,1.49,3.21,4.81):
                C=np.array(rp(t,z));D=np.array((math.cos(t),math.sin(t),0.))
                a=np.linalg.norm(hit(ray,n,C+D*66.,-D,66.)-C)
                b=cast_r(ray,k,t,z) if k==SADDLE else np.linalg.norm(hit(ray,k,C,D,58.)-C)
                u=float(b-a)
                if not .15<u<1.06:raise ValueError(f"real chamber/nut carrier must not intersect {n} at {z}: {u}")
                seat.append(u)
    plate=W[RAM]
    for j,t in enumerate((.0,.436,.992,1.57,2.48,3.4,4.7,5.51)):
        D=(math.cos(t),math.sin(t),0.)
        z=RAM0+3.48;p=(0.,Y0,z)
        k=(0.,Y0,z+DOWN)
        a=np.linalg.norm(hit(ray,RAM,p,D,56.)-np.array(p))
        b=np.linalg.norm(hit(ray,CH,k,D,59.)-np.array(k))
        if not .422<b-a<.688:raise ValueError("actual sleeve is not free at shown pressing depth")
        widths.append(float(b-a))
    T=[]
    # Real world-space ray profiles, including mating screw advance through
    # intermediate poses. The screw rotates and lowers by the same pitch
    # phase, while the protected nut is fixed to the independent arch.
    for dz in np.linspace(0.,DOWN,13):
        turn=dz/PF*math.tau
        for zz in (117.35,120.38,123.54,125.11):
            for b in (.138,.593,1.28,2.196,3.107,4.363,5.649):
                r0=cast_r(ray,NUT,b,zz)
                r1=cast_r(ray,SCREW,b-turn,zz-dz)
                if not .120<r0-r1<.490:
                    raise ValueError(f"actual helix interference or loss of fit at travel {dz:.4f}, phase {b:.4f}: {r0-r1:.6f}")
                T.append(r0-r1)
    helical=[cast_r(ray,SCREW,float(t),138.193) for t in np.linspace(.03,6.25,33)]
    if max(helical)-min(helical)<1.13:raise ValueError("helical ridge is not cut into the geometry")
    rz0=float(plate[:,2].min())
    comp("physical static flat press face",rz0,RAM0,.00022)
    G=rz0+DOWN-31.02
    if not 15.05<G<15.65:raise ValueError("real space for compressed geometric witness")
    rim=W[CH][:,2].max()
    if rz0-rim<8.15:raise ValueError("physical plate does not clear the load opening")
    return {"actual_chamber_and_nut_carrier_radial_clearance_mm":[round(min(seat),6),round(max(seat),6)],
            "actual_basin_reachable_through_drain_windows":len(ports),
            "actual_dry_sump_hit_range_mm":[round(min(ports),5),round(max(ports),5)],
            "pressed_ellipse_positive_plate_clearance_mm":[round(min(widths),6),round(max(widths),6)],
            "thread_independently_raycast_mated_poses":13,
            "actual_thread_fit_clearance_mm":[round(min(T),6),round(max(T),6)],
            "true_helical_ridge_radial_change_mm":round(max(helical)-min(helical),6),
            "single_turn_nominal_translation_mm":PF,"simultaneous_press_travel_mm":round(-DOWN,6),
            "geometric_compressed_witness_space_mm":round(G,6),
            "neutral_actual_load_clearance_mm":round(rz0-rim,6),
            "dry_geometry_only_no_recycling_or_force_claim":True}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=PARTS or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("only independent prepared asset parts allowed")
    W={};S=[]
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            a=min((f.calc_area() for f in b.faces),default=0.)
            E=len(b.verts)-len(b.edges)+len(b.faces);exp=GENUS.get(n,0 if n in ANNULAR else 2)
            if e or v<=0. or a<1.e-14 or not o.data.uv_layers or E!=exp:
                raise ValueError(f"{n}: open={e}, volume={v}, area={a}, Euler={E}/{exp}, UV={len(o.data.uv_layers)}")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"real_pressure_motion_and_drain_paths":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)), "passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H400 Tidemend")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H400 QA "+json.dumps(R),flush=True)





CAM={
 "hero":((.312,-.389,.300),(.000,-.011,.083),.312,.848),
 "load":((.281,-.336,.325),(.005,-.017,.079),.312,.860),
 "press":((.312,-.389,.300),(.000,-.011,.073),.306,.854),
 "eject":((.300,-.405,.256),(.008,-.059,.050),.305,.811),
 "drains":((.095,-.242,.235),(.000,-.026,.034),.181,.815),
 "thread":((.208,-.212,.241),(.000,-.011,.132),.148,.848),
 "rear":((-.280,.334,.244),(.003,.010,.082),.293,.856),
 "parts":((.315,-.412,.332),(.039,-.049,.058),.382,.796)}
AX={CH,"18 Left removable chamber grasp tab","19 Right removable chamber grasp tab"}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if v=="press":
        D=tr(0.,Y0,DOWN)@Matrix.Rotation(DOWN/PF*math.tau,4,"Z")@tr(0.,-Y0,0.)
        for n in HANDLE:O[n].matrix_world=D@O[n].matrix_world
        for n in RAMGROUP:O[n].matrix_world=tr(0.,0.,DOWN)@O[n].matrix_world
    if v=="load":
        for n in AX|{GRID}:O[n].matrix_world=tr(0.,-61.20,-23.44)@O[n].matrix_world
    if v=="eject":
        for n in AX:O[n].matrix_world=tr(8.,-83.0,-23.44)@O[n].matrix_world
        O[GRID].matrix_world=tr(8.,-83.,20.45)@O[GRID].matrix_world
    if v=="drains":
        for n in AX|RAMGROUP|HANDLE|{SADDLE,NUT,*FRAME,"14 Left top shoulder beam","15 Right top shoulder beam"}:O[n].hide_render=True
    if v=="parts":
        for n in AX:O[n].matrix_world=tr(102.,-17.,-23.44)@O[n].matrix_world
        O[GRID].matrix_world=tr(117.,-121.,-26.31)@O[GRID].matrix_world
        O[BOWL].matrix_world=tr(-23.,-120.,-6.46)@O[BOWL].matrix_world
def photo(c,v):
    p=mat("Photo only muted dark studio olive stone",.89,(.154,.180,.143))[0]
    q=mat("Photo only warm green high back wall",.922,(.195,.218,.171))[0]
    w=mat("Photo only warm oatmeal in rebuilt cube witness",.844,(.559,.439,.313))[0]
    a=mat("Photo only muted pale clay sample edges",.825,(.670,.472,.342))[0]
    bb(c,"Photo only wide subdued weighing table",(-1640.,1850.),(-1540.,1660.),(-28.,-.073),46.7,p)
    bb(c,"Photo only distant studio backing",(-1540.,1540.),(466.,528.),(-.43,1212.),33.4,q)
    def blank_cake(n,b,h,m,x,y):
        Z=((b,.898),(b+.50,.968),(b+1.21,.974),(h-.68,.974),(h,.918))
        V=[[(x+RX*r*math.cos(t),y+RY*r*math.sin(t),z) for t in np.arange(72)*math.tau/72] for z,r in Z]
        closed_loft(c,n,V,m,False)
    if v=="press":
        blank_cake("Photo only abstract compressed mixture between the actual two faces",31.025,RAM0+DOWN-.005,w,0.,Y0)
    if v=="eject":
        blank_cake("Photo only selected physical ejection witness",31.025+20.45,46.445+20.45,w,8.,Y0-83.)
    if v=="load":
        rng=np.random.default_rng(812820)
        for i,(x,y) in enumerate((a,b) for a in (-23.,-7.8,8.2,23.4) for b in (-10.7,.28,11.1)):
            w0=float(rng.uniform(3.8,5.1));d=float(rng.uniform(3.2,4.7));z=float(rng.uniform(12.5,20.2))
            bb(c,"Photo only separate irregular leftover piece "+str(i),
                (x-w0,x+w0),(Y0-61.2+y-d,Y0-61.2+y+d),(7.62,z),2.31,w if i%3 else a)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm muted room and geometric contact only",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.15
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("quiet warm softbox to skim the perforated floor and crank",(-.194,-.334,.449),65.2,.236,.328,(1.,.896,.738),(.011,-.036,.075)),
        ("restrained garden glint along the real exposed helix",(.341,-.088,.319),38.8,.143,.245,(.840,.919,1.),(-.005,-.014,.099)),
        ("soft warm side outline across the formed green portal",(.012,.372,.409),57.0,.255,.294,(1.,.945,.793),(.011,-.014,.078)),
        ("low neutral fill for cup drainage detail",(.058,-.327,.117),8.3,.174,.181,(.955,.922,.834),(.029,-.037,.045))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
