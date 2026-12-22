"""H362 original separate pronged hair dryer diffuser, dry fixture only.

Parlux MagicSense, Philips CP9134/01 and ghd own photos establish this
category independently of narrow concentrating outlets. The sage plenum and
terracotta tip surfaces are original. A202 supplies a measured immutable dry
computer fixture; that dryer and its appliances/cord never enter the asset.
No airflow quantities, heat, real fit, retention, hair effect or safety claim.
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

ID="H362"
CORE="sage open funnel shell"
DISC="terracotta perforated concave disc"
TAIL="oval dryer adapter outer support"
BAND="warm champagne rim lipping"
FIXTURE="吹风机_中空风筒和收束风嘴"
BINS=(.0140,.0254,.0368,.0478,.0586,.0689)
NC=24
JP=40
N0=176
AP=2*pi/NC
M={}
GROUP=([(1,j) for j in range(1,24,4)]+[(3,j) for j in range(0,24,2)])

def E(t):
    q=max(0.,min(1.,float(t)));return q*q*(3.-2.*q)

def xyz(a,r,z):
    return r*cos(a),r*sin(a),z

def oval(a,w,h):
    return ((cos(a)/w)**2+(sin(a)/h)**2)**-.5

def reg(a,z):
    # Analytic broad fit interpolant, independently checked against the actual
    # A202 glTF triangle body at 4 axial stations and during dry placement.
    return oval(a,.0210,.0130-.12*min(z,0.))

def pos_shell(a,r,z):
    q=E((z-.002)/.047)
    return xyz(a,oval(a,r,r*(.675+.325*q)),z)

def rings(P,fun,n=N0,wrap=True):
    V=[fun(z,r,2*pi*a/n) for z,r in P for a in range(n)]
    F=[];U=[];K=[]
    for j in range(len(P) if wrap else len(P)-1):
        k=(j+1)%len(P)
        for a in range(n):
            b=(a+1)%n
            F.append((j*n+a,j*n+b,k*n+b,k*n+a))
            U.append(((a/n,j/len(P)),((a+1)/n,j/len(P)),((a+1)/n,(j+1)/len(P)),(a/n,(j+1)/len(P))))
            K.append(0)
    if not wrap:
        for j in (0,len(P)-1):
            k=len(V);V.append(tuple(np.mean(V[j*n:(j+1)*n],axis=0)))
            for a in range(n):
                F.append((j*n+a,j*n+(a+1)%n,k))
                U.append(tuple((.5+.432*cos(2*pi*p/n),.5+.432*sin(2*pi*p/n)) for p in (a,(a+1)%n))+((.5,.5),))
                K.append(0)
    return V,F,U,K

def body():
    p= ((.0015,.02678),(.0020,.0286),(.00382,.0300),(.00628,.0316),(.01031,.0335),
       (.0145,.03575),(.019,.0393),(.0235,.0445),(.029,.0520),(.0355,.05965),
       (.0420,.0666),(.0475,.0712),(.0530,.07465),(.0582,.07705),(.06345,.07856),
       (.0690,.07925),(.0744,.07910),(.07901,.07850),(.08245,.07721),(.08456,.07596),
       (.08529,.07459),(.08504,.07307),(.0839,.07192),(.08224,.0712),(.0788,.07094),
       (.0738,.07110),(.0700,.07123),(.06735,.07112),(.06569,.07065),(.0648,.06977),
       (.06480,.06899),(.06433,.06884),(.06342,.06934),(.06192,.07041),(.0573,.07165),
       (.0521,.07092),(.0475,.0687),(.0420,.0642),(.0354,.0575),(.02894,.05013),
       (.0230,.0429),(.01856,.0371),(.0138,.03338),(.0099,.03130),(.00710,.02953),
       (.00534,.02823),(.0045,.02705),(.0045,.02594),(.00358,.02544),(.0020,.02584))
    def f(z,r,a):
        # Muted drawn channels under the large bowl, not an ornamental glow.
        k=E((z-.025)/.025)*(1.-E((z-.061)/.012))*E((r-.072)/.005)
        return pos_shell(a,r+.00042*k*(.55+.45*cos(66*a))**3,z)
    v,f0,u,m=rings(p,f,n=264)
    for i,q in enumerate(f0):
        if min(v[j][2] for j in q)>.0827:m[i]=1
    return v,f0,u,m

def band():
    p=((.06773,.07822),(.06773,.07875),(.06793,.07921),(.06824,.07958),(.0689,.07974),
       (.06961,.07970),(.07007,.07956),(.07042,.07920),(.07044,.07843),(.06977,.07814),
       (.06826,.07814))
    return rings(p,lambda z,r,a:xyz(a,r,z),n=264)

def sleeve():
    # One continuous oval socket with chamfer and molded retaining shoulder.
    p= ((-.0221,.00066),(-.02169,.00059),(-.0210,.00060),(-.0180,.00059),(-.015,.00059),
       (-.0115,.00059),(-.0085,.00059),(-.0055,.00059),(-.0030,.00059),(-.00105,.00066),
       (.0010,.00083),(.00248,.00182),(.00380,.00335),(.00435,.00423),(.00412,.00551),
       (.00345,.00598),(.00211,.00639),(.00042,.00636),(-.0020,.00588),(-.0049,.00525),
       (-.009,.00494),(-.013,.00491),(-.0164,.00482),(-.0198,.00467),(-.02145,.00399),
       (-.0221,.00326),(-.02245,.00260),(-.02244,.00157),(-.02230,.0010))
    return rings(p,lambda z,r,a:xyz(a,reg(a,z)+r,z),n=208)

def landing(i):
    v=[];f=[];u=[];k=[]
    prof=((-.01945,.00067),(-.01925,.00045),(-.01877,.000326),(-.01817,.000297),(-.0156,.000277),
          (-.0132,.000272),(-.0100,.000262),(-.0074,.000269),(-.0050,.000287),
          (-.0031,.000326),(-.00230,.00043),(-.00199,.00067),(-.00204,.000895),
          (-.00278,.001012),(-.00457,.001013),(-.0091,.001006),(-.0132,.001012),
          (-.0172,.001013),(-.01897,.000934),(-.01945,.000851))
    N=46;q=i*pi/2;edge=.194 if i%2 else .171
    for z,u0 in prof:
        for j in range(N+1):
            t=2*j/N-1.;a=q+edge*t
            v.append(xyz(a,reg(a,z)+u0+(.000142*abs(t)**4 if u0<.00060 else 0.),z))
    J=N+1
    for i0 in range(len(prof)):
        n=(i0+1)%len(prof)
        for a in range(J-1):
            f.append((i0*J+a,i0*J+a+1,n*J+a+1,n*J+a));k.append(0)
            u.append(((a/N,i0/len(prof)),((a+1)/N,i0/len(prof)),((a+1)/N,(i0+1)/len(prof)),(a/N,(i0+1)/len(prof))))
    # Both ends of the nearly convex small landing profile are capped.
    for a in (0,N):
        b=len(v);v.append(tuple(np.mean([v[j*J+a] for j in range(len(prof))],axis=0)))
        for j in range(len(prof)):
            n=(j+1)%len(prof);f.append((j*J+a,n*J+a,b));k.append(0)
            u.append(((j/len(prof),.029),(n/len(prof),.031),(.4,.06)))
    return v,f,u,k

def face_z(r):
    return .0557+.01030*(r/.0689)**2

def cell(j,c,u,v):
    return (c+.5+u*.5)*AP,BINS[j]+((v+1.)*.5)*(BINS[j+1]-BINS[j])

def sq(a):
    u,v=cos(a),sin(a);m=max(abs(u),abs(v));return u/m,v/m

def vent(j,c,a):
    x=cos(a);y=sin(a)
    if (j,c) in GROUP:
        # Round section in actual metric at each holder base.
        A,rr=cell(j,c,0.,0.)
        br=.00252 if j==3 else .00225
        return br*x/(rr*AP*.5), br*y/((BINS[j+1]-BINS[j])*.5)
    n=2.07 if j%2 else 2.46
    g=(abs(x)**n+abs(y)**n)**(-1./n)
    q=.47+.013*cos(c*AP)
    p=.423+.030*sin(c*AP+j*.53)
    return q*x*g,p*y*g

def plate():
    V=[];F=[];U=[];K=[];D={}
    def add(a,r,z):
        q=xyz(a,r,z);h=tuple(round(k,10) for k in q)
        if h not in D:D[h]=len(V);V.append(q)
        return D[h]
    def f0(f,k=0):
        F.append(f);K.append(k)
        U.append(tuple((.5+V[i][0]/.156,.5+V[i][1]/.156) for i in f))
    Q=[sq(2*pi*k/JP) for k in range(JP)]
    P=((0.,0.,1.),(.575,0.,1.),(.913,0.,1.),(1.,-.04,1.),(1.06,-.29,.98),(1.06,-.72,.98),
       (1.,-.96,1.),(.914,-1.,1.),(.57,-1.,1.),(0.,-1.,1.))
    angular=[]
    for j in range(len(BINS)-1):
        for c in range(NC):
            I=[]
            for w,d,u0 in P:
                I.append([])
                for k,(x,y) in enumerate(Q):
                    x0,y0=vent(j,c,2*pi*k/JP)
                    a,r=cell(j,c,x*(1.-w)+w*u0*x0,y*(1.-w)+w*u0*y0)
                    I[-1].append(add(a,r,face_z(r)+d*.00245))
            for w in range(len(P)-1):
                for k in range(JP):
                    t=(k+1)%JP
                    f0((I[w][k],I[w][t],I[w+1][t],I[w+1][k]),int(w>4))
            if j==len(BINS)-2:
                a=[i for i,k in enumerate(Q) if abs(k[1]-1.)<1e-8];a.sort(key=lambda k:Q[k][0])
                for x,y in zip(a,a[1:]):f0((I[0][x],I[0][y],I[-1][y],I[-1][x]),1)
            if j==0:
                a=[i for i,k in enumerate(Q) if abs(k[1]+1.)<1e-8];a.sort(key=lambda k:Q[k][0])
                for i in a[:-1]:angular.append(cell(j,c,Q[i][0],-1.)[0])
    # The disc center is genuinely hollow for the central tubular finger.
    A=((.0140,0.),(.0100,0.),(.0058,0.),(.00337,0.),(.00223,-.00013),(.002204,-.00032),
       (.002204,-.00216),(.00250,-.00242),(.00410,-.00245),(.0079,-.00245),(.014,-.00245))
    I=[[add(a,r,face_z(r)+z) for a in angular] for r,z in A]
    for j in range(len(A)-1):
        for k in range(len(angular)):
            q=(k+1)%len(angular)
            f0((I[j][k],I[j][q],I[j+1][q],I[j+1][k]),int(j>6))
    return V,F,U,K

def stem_coords(j,c):
    if j<0:return 0.,0.,.02565,.00359,.00174,.0
    a,r=cell(j,c,0.,0.)
    if j==3:return a,r,.02505+.0029*sin(c*AP+.24),.00378,.00163,.039
    return a,r,.02755+.00120*cos(c*AP+.31),.00343,.00157,.030

def stem(j,c):
    a,r,h,w,ri,s=stem_coords(j,c);df=face_z(r)
    P=((- .00079,w*.64),(-.00077,w*.83),(-.00064,w*.960),(-.00036,w*.995),
       (.00038,w),(.0013,w*.999),(.0023,w*.974),(.0046,w*.918),(.00749,w*.890),
       (.01140,w*.814),(.0143,w*.757),(.0171,w*.733),(h-.0034,w*.700),(h-.0016,w*.661),
       (h-.00065,w*.612),(h-.00018,w*.567),(h,w*.530),(h-.000006,ri*.963),
       (h-.00022,ri*.85),(h-.00074,ri*.794),(h-.0023,ri*.786),(h-.0046,ri*.79),
       (.01225,ri*.866),(.00775,ri*.92),(.0035,ri*.970),(.0000,ri*1.00),(-.00061,ri*1.07),
       (-.00081,ri*1.10))
    def fn(z,d,b):
        dx=(r+s*z)*cos(a);dy=(r+s*z)*sin(a)
        k=.000067*ss_(z/h)*(1.-E((z-(h-.002))/.002))*cos(7*b)
        return dx+(d+k)*cos(b),dy+(d+k)*sin(b),df+z
    g=rings(P,fn,n=104)
    v,f,u,K=g
    for i,p in enumerate(f):
        z0=np.mean([v[k][2] for k in p])-df
        if z0>h-.00625:K[i]=1
    return g

def ss_(t):
    return E((t-.14)/.80)

def parts():
    z=[(CORE,body(),("sage","highlight"),0),(BAND,band(),("band",),0),
       (TAIL,sleeve(),("socket",),0),(DISC,plate(),("face","darkface"),2-2*(NC*(len(BINS)-1)+1)),
       *[(f"oval inset grip landing {j+1}",landing(j),("grip",),2) for j in range(4)]]
    for k,(j,c) in enumerate(GROUP,1):
        z.append((f"air finger {k:02d}",stem(j,c),("face","tip"),0))
    z.append(("air finger 19",stem(-1,0),("face","tip"),0))
    return [("H362 "+n,v,k,e) for n,v,k,e in z]

def materials(out):
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1536,dtype=np.float32)[None,:]
    v=np.linspace(0.,1.,573,dtype=np.float32)[:,None]
    r=.548+.047*np.sin(2*pi*(235*u-159*v))+.033*np.cos(2*pi*(102*u+177*v))+.018*np.cos(2*pi*(328*u+87*v))
    q=.611+.059*np.cos(2*pi*(333*u+151*v))+.020*np.cos(2*pi*(81*u-219*v))
    b=.443+.048*np.cos(2*pi*(191*u+5.4*v))+.032*np.sin(2*pi*(179*u-261*v))
    A=image_from_values(ID+" dry fine drawn polymer",r,T/"dry-sage-rough.png","Non-Color")
    D=image_from_values(ID+" terracotta frost",q,T/"terra-frost-rough.png","Non-Color")
    B=image_from_values(ID+" hand finished warm ring",b,T/"warm-band-rough.png","Non-Color")
    for k,n,c,r,m,im in (("sage","frosted grey juniper",(.132,.203,.156),.555,.061,A),
                         ("highlight","warm thyme edge",(.201,.277,.198),.542,.068,A),
                         ("band","satin warm champagne retaining line",(.305,.218,.130),.461,.736,B),
                         ("socket","deep smoked green support",(.096,.139,.103),.629,.037,A),
                         ("grip","black olive soft lining",(.047,.063,.046),.741,.024,None),
                         ("face","terracotta warm shale face",(.291,.129,.091),.602,.026,D),
                         ("darkface","rosewood inner chamber",(.161,.069,.054),.651,.023,D),
                         ("tip","lightly darker terra soft ends",(.228,.084,.061),.629,.018,D)):
        m0=bpy.data.materials.new(ID+" "+n);m0.diffuse_color=(*c,1.);m0.use_nodes=True
        f=m0.node_tree;p=f.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=m0.diffuse_color;p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.259
        if im:
            a=f.nodes.new("ShaderNodeTexImage");a.image=im;f.links.new(a.outputs["Color"],p.inputs["Roughness"])
        M[k]=m0

def mesh(n,g,ks,χ):
    V,F,U,K=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    l=d.uv_layers.new(name="H362 true drilled bowl UV")
    for k in ks:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,q in zip(p.loop_indices,U[j]):l.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def p202(out):
    return out.parents[2]/"A202"/"A202.glb"

def raw202(path):
    with path.open("rb") as f:
        magic,version,sz,ch,k=struct.unpack("<4sIIII",f.read(20));j=json.loads(f.read(ch))
        n,kind=struct.unpack("<II",f.read(8));buf=f.read(n)
    if magic!=b"glTF" or version!=2 or kind!=0x004e4942 or sz!=path.stat().st_size:
        raise ValueError("missing authentic preserved A202 geometry")
    ns=[n for n in j.get("nodes",[]) if n.get("name")==FIXTURE]
    if len(ns)!=1 or "mesh" not in ns[0] or any(k in ns[0] for k in ("translation","scale","rotation","matrix")):
        raise ValueError("dry A202 independent nozzle specimen topology changed")
    def acc(i):
        a=j["accessors"][i];b=j["bufferViews"][a["bufferView"]];dtype={5126:"<f4",5125:"<u4",5123:"<u2"}[a["componentType"]]
        n={"VEC3":3,"SCALAR":1}[a["type"]]
        return np.ndarray((a["count"],n),dtype,buffer=buf,offset=a.get("byteOffset",0)+b.get("byteOffset",0),
            strides=(b.get("byteStride",np.dtype(dtype).itemsize*n),np.dtype(dtype).itemsize))
    V=[];F=[]
    for p in j["meshes"][ns[0]["mesh"]]["primitives"]:
        t=acc(p["attributes"]["POSITION"]).astype("float64")-[0.,.132,.247]
        o=len(V);V.extend(tuple(x) for x in t)
        F.extend(tuple(int(k)+o for k in row) for row in acc(p["indices"]).reshape(-1,3))
    return V,F

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update();s=bpy.context.scene
    return s,{o.name:o for o in s.objects if o.type=="MESH"}

def get(O,k):
    q=[o for n,o in O.items() if k in n]
    if len(q)!=1:raise ValueError("destination mesh missing, duplicate or mismatched identity "+k)
    return q[0]

def tree(o,dz=0.):
    W=Matrix.Translation((0.,0.,dz))@o.matrix_world
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=27:raise ValueError("unexpected non-attachment mesh or missing finger")
    v=0;V=[]
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
        χ=len(b.verts)-len(b.edges)+len(b.faces)
        q=2-2*(NC*(len(BINS)-1)+1) if DISC in n else (2 if "landing" in n else 0)
        if χ!=q or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-16 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"not genuine closed part around apertures {n,χ,q}")
        v+=len(b.verts);V.extend(tuple(o.matrix_world@k.co) for k in o.data.vertices);b.free()
    dm=np.ptp(V,axis=0)*1e3
    if not(158.<dm[0]<161. and 158.<dm[1]<161. and 110<dm[2]<116):
        raise ValueError(f"bad full-size independent bowl bounds {dm}")
    C=tree(get(O,CORE));P=tree(get(O,DISC));A=tree(get(O,TAIL));B=tree(get(O,BAND))
    if not C.overlap(P) or not C.overlap(A) or not C.overlap(B):
        raise ValueError("plenum, retaining lip or exit grille is suspended")
    feet=[get(O,f"inset grip landing {i}") for i in range(1,5)]
    if any(not A.overlap(tree(o)) for o in feet):raise ValueError("separate soft socket seats are not bonded")
    ng=len(BINS)-1
    ports=0
    for j in range(ng):
        for c in range(NC):
            a,r=cell(j,c,0.,0.)
            for da in (-AP*.081,0.,AP*.081):
                for dr in (-.00084,0.,.00084):
                    o=xyz(a+da,r+dr,.084);d=(0.,0.,-1.)
                    if P.ray_cast(o,d,.035)[0] is not None:
                        raise ValueError(f"the plate's round/taper vents are painted shut or bad size {j,c,da,dr}")
                    ports+=1
    ng=0;proof=[]
    for i,(j,c) in enumerate(GROUP+[(-1,0)],1):
        a,r,h,R0,ri,k=stem_coords(j,c)
        d=Vector((k*cos(a),k*sin(a),1.));d.normalize()
        o=tree(get(O,f"air finger {i:02d}"))
        if not P.overlap(o):raise ValueError(f"loose air finger backing {i}")
        at=[]
        for x in (-.00054,0.,.00054):
            for y in (-.00054,0.,.00054):
                p=Vector(xyz(a,r,face_z(r)))+Vector((x,y,0.))-d*.004
                if o.ray_cast(p,d,h+.008)[0] is not None or P.ray_cast(p,d,.009)[0] is not None:
                    raise ValueError(f"empty pipe not truly connected to rear chamber {i,x,y}")
                at.append(h*1e3);ng+=1
        proof.extend(at)
    v0,f0=raw202(p202(out));F=BVHTree.FromPolygons(v0,f0,all_triangles=True)
    step=[]
    for d in (0.,.002,.005,.009,.014,.019,.023,.028):
        if F.overlap(tree(get(O,TAIL),d)) or any(F.overlap(tree(o,d)) for o in feet) or F.overlap(tree(get(O,CORE),d)):
            raise ValueError(f"measured A202 old mouth meshes collide during dry fit {d}")
        step.append(d*1e3)
    gap=[]
    cs=[A]+[tree(o) for o in feet]
    for z in (-.019,-.014,-.009,-.004):
        for a in np.linspace(0.,2*pi,60,endpoint=False):
            o=xyz(a,.045,z);d=(-cos(a),-sin(a),0.)
            p=F.ray_cast(o,d,.035)[0]
            if p is None:raise ValueError(f"wrong old fixture datum {z,a}")
            b=[]
            for q in cs:
                w=q.ray_cast((0.,0.,z),(-d[0],-d[1],0.),.038)[0]
                if w is not None:b.append(sqrt(w[0]*w[0]+w[1]*w[1]))
            if not b:raise ValueError(f"fake oval slip socket {z,a}")
            c=(min(b)-sqrt(p[0]*p[0]+p[1]*p[1]))*1e3
            if not .090<c<.910:raise ValueError(f"unsuitable display clearance to old immutable nozzle {z,a,c}")
            gap.append(c)
    # The unmodified A202 throat has not been converted into a diffuser.
    axial=[F.ray_cast((x,y,.012),(0.,0.,-1.),.028)[0]
          for x in (-.009,-.006,0.,.006,.009) for y in (-.004,0.,.004)]
    if any(a is not None for a in axial):raise ValueError("staged actual old axial center no longer genuinely hollow")
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            mag,version,total,sz,k=struct.unpack("<4sIIII",f.read(20));J0=json.loads(f.read(sz))
        if mag!=b"glTF" or version!=2 or k!=0x4e4f534a or len(J0.get("meshes",[]))!=27 or len(J0.get("images",[]))<3:
            raise ValueError("portable head lost separate elements or material maps")
        if any("bufferView" not in p for p in J0["images"]):raise ValueError("external material file in portable GLB")
    return {"format":fmt,"independent_closed_parts":len(O),"welded_vertices":v,"bounds_mm":np.round(dm,5).tolist(),
            "true_disc_ports":NC*(len(BINS)-1)+1,"disc_radial_probe_passes":ports,"hollow_air_fingers":19,
            "linked_through_tube_rays":ng,"through_finger_heights_mm":[min(proof),max(proof)],
            "actual_A202_nozzle_triangles":len(f0),"actual_A202_dry_clearance_samples":len(gap),
            "actual_A202_dry_clearance_mm":[min(gap),max(gap)],"dry_insertion_positions_mm":step,
            "scope":"actual old digital mesh only; no real compatibility, air, heat or hair behavior claims"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[mesh(*q) for q in parts()]
    P[0]["scope"]="Original standalone diffuser, exact untouched digital A202 demo fixture only. No air or heat performance rating."
    P[0]["refs"]="https://www.parlux.it/en/products/magicsense-diffuser ; https://www.documents.philips.com/assets/20220426/96cc9de7be0644148d48ae83009f5093.pdf ; https://www.ghdhair.com/hair-dryers/ghd-hair-dryer-diffuser-p-281"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(A),flush=True)

def fitted(out,scene,O):
    present=set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(p202(out)),merge_vertices=True)
    st=[o for o in scene.objects if o not in present]
    if sum(FIXTURE in q.name for q in st)!=1:raise ValueError("authentic preserved dryer cannot be staged")
    C=Matrix.Rotation(-pi/2.,4,"X")@Matrix.Translation((0.,.247,-.132))
    for o in st:
        if any(k in o.name for k in ("壁座","背板","电源线","插头","插销","收纳线扣")):
            o.hide_render=True
        o.matrix_world=C@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.096,.073,.055,1.)
    m.inputs["Roughness"].default_value=.902;m.inputs["Specular IOR Level"].default_value=.187
    floor.location.z=-.0246
    if view=="fitted":
        fitted(out,sc,O);floor.location.z=-.207
    elif view=="socket":
        X=Matrix.Rotation(1.74,4,"X")
        for o in O.values():o.matrix_world=X@o.matrix_world
        floor.location.z=-.089
    V={"hero":((.174,-.220,.238),(0.,0.,.0515),.235,.85,-1.64),
       "ports":((.082,-.119,.191),(.010,-.004,.072),.171,.82,-1.64),
       "socket":((.055,.184,.120),(0.,-.030,.0015),.223,.81,-1.61),
       "fitted":((.353,-.327,.307),(0.,-.026,-.045),.418,1.04,-1.68)}
    P,A,S,R,E0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=E0
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.18
    w.inputs["Color"].default_value=(.259,.220,.170,1.)
    for l in sc.objects:
        if l.type!="LIGHT":continue
        power=(7.6 if view=="ports" else (35.9 if view=="fitted" else 17.7))
        if l.location.x<0:
            off=(-.178,-.156,.177) if view!="ports" else (-.091,-.060,.095)
            l.data.energy=power;l.data.size=.144 if view!="ports" else .055;l.data.size_y=.057 if view!="ports" else .025
            l.data.color=(1.,.894,.798)
        elif l.location.y>0:
            off=(.149,.132,.156) if view!="ports" else (.086,.070,.070)
            l.data.energy=power*.642;l.data.size=.133 if view!="ports" else .052;l.data.size_y=.058 if view!="ports" else .025
            l.data.color=(.862,.940,1.)
        else:
            off=(.133,-.160,.057) if view!="ports" else (.064,-.071,.028)
            l.data.energy=power*.372;l.data.size=.127 if view!="ports" else .064;l.data.size_y=.046 if view!="ports" else .019
        l.location=tuple(x+y for x,y in zip(A,off));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","ports","socket","fitted"),default="hero")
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
