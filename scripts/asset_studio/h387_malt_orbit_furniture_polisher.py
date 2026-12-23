"""Malt Orbit | H387 compact domestic furniture polisher, inert digital shape.

A soft nonabrasive bonnet is distinctly layered from a dry off-center
geometric puck and its stationary decorative collar. No motor, battery,
accelerated motion, electrical components or performance simulation.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H387"
REFS=("https://www.ryobi.co.nz/products/buffers/18v-one-150mm-random-orbital-buffer-polisher-tool-only ; "
      "https://www.blackanddecker.com/products/bcbmt120wc1ff")
Y=.028
OFF=.0068
O={}
FIB=("Oat pile tuft crowns","Caramel pile tuft flecks")
COUNTS=(2050,660)
DISC=("Broad unpowered chamfered backing plate","Soft tapered broad polishing foam","Woven oatmeal bonnet with buried cap edge",
      "Elastic gathered concealed bonnet rim","Bed seam bronze textile braid",*FIB)

def E(t):
    t=np.clip(t,0.,1.)
    return t*t*t*(t*(t*6-15)+10)

def cat(P,shape=.5,n=52):
    Q=[np.asarray(v,dtype=float) for v in P];Q=[2*Q[0]-Q[1],*Q,2*Q[-1]-Q[-2]]
    R=[]
    for i in range(len(Q)-3):
        A,B,C,D=Q[i:i+4]
        v=(0.,np.linalg.norm(B-A)**shape,np.linalg.norm(C-B)**shape,np.linalg.norm(D-C)**shape)
        t0,t1,t2,t3=np.cumsum(v)
        t=np.linspace(t1,t2,n,endpoint=False)[:,None]
        A1=(t1-t)/(t1-t0)*A+(t-t0)/(t1-t0)*B
        A2=(t2-t)/(t2-t1)*B+(t-t1)/(t2-t1)*C
        A3=(t3-t)/(t3-t2)*C+(t-t2)/(t3-t2)*D
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2
        B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3
        R.extend((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    R.append(Q[-2])
    return np.asarray(R)

def resample(P,step=.00118):
    q=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    r=np.linspace(0.,q[-1],1+int(q[-1]/step))
    V=np.stack([np.interp(r,q,p) for p in P.T],axis=1)
    return r,V


def corner(W,H,r,i,N=28):
    r=min(r,W*.94,H*.94)
    q=(i//N)%4;a=pi*.5*(q+(i%N)/(N-1))
    return ((W-r)*(1 if q in (0,3) else -1)+r*cos(a),(H-r)*(1 if q in (0,1) else -1)+r*sin(a))

def stack(P,fn,ring=112,c=True):
    V=[fn(p,j) for p in P for j in range(ring)];F=[];U=[]
    J=len(P)
    for i in range(J if c else J-1):
        a=(i+1)%J
        for j in range(ring):
            k=(j+1)%ring;F.append((i*ring+j,i*ring+k,a*ring+k,a*ring+j))
            U.append(((j/ring,i/J),((j+1)/ring,i/J),((j+1)/ring,(i+1)/J),(j/ring,(i+1)/J)))
    if not c:
        for i in (0,J-1):
            f=len(V);V.append(tuple(np.mean(V[i*ring:(i+1)*ring],axis=0)))
            for j in range(ring):
                k=(j+1)%ring;F.append((i*ring+j,i*ring+k,f))
                U.append(tuple((.5+.45*cos(2*pi*t/ring),.5+.45*sin(2*pi*t/ring)) for t in (j,k))+((.5,.5),))
    return V,F,U

def around_x(P,y,z,N=140,c=True):
    return stack(P,lambda p,i:(p[0],y+p[1]*cos(2*pi*i/N),z+p[1]*sin(2*pi*i/N)),N,c)

def frame(V):
    T=np.gradient(V,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    b=np.cross(T[0],(0.,0.,1.))
    if np.linalg.norm(b)<.15:b=np.eye(3)[np.argmin(np.abs(T[0]))]
    b-=T[0]*np.dot(b,T[0]);b/=np.linalg.norm(b)
    N=[]
    for t in T:
        b=b-t*np.dot(b,t);b/=np.linalg.norm(b);N.append(b.copy())
    N=np.asarray(N);return N,np.cross(T,N)

def tubular(a,V,W,H,N=44,inner=None):
    X,Y=frame(V);u=np.linspace(0.,2*pi,N,endpoint=False)
    def r(wa,ha):
        return (V[:,None,:]+X[:,None,:]*np.asarray(wa)[:,None,None]*np.cos(u[None,:,None])+
                Y[:,None,:]*np.asarray(ha)[:,None,None]*np.sin(u[None,:,None])).reshape(-1,3)
    J=len(V);K=J*N;Z=r(W,H)
    if inner is not None:Z=np.vstack((Z,r(inner,inner)))
    verts=[tuple(v) for v in Z];F=[];UV=[]
    for layer in range(1 if inner is None else 2):
        for i in range(J-1):
            for j in range(N):
                k=(j+1)%N;f=(i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j)
                F.append(tuple(layer*K+t for t in f[::1 if layer==0 else -1]))
                u0=((j/N,i/(J-1)),((j+1)/N,i/(J-1)),((j+1)/N,(i+1)/(J-1)),(j/N,(i+1)/(J-1)))
                UV.append(u0[::1 if layer==0 else -1])
    for i in (0,J-1):
        if inner is None:
            w=len(verts);verts.append(tuple(V[i]))
        for j in range(N):
            k=(j+1)%N
            if inner is None:
                F.append((i*N+j,i*N+k,w));p=(.5,.5)
            else:
                F.append((i*N+j,i*N+k,K+i*N+k,K+i*N+j));p1=(.18,.44);p2=(.19,.46)
            UV.append(((.5+.45*cos(2*pi*j/N),.5+.45*sin(2*pi*j/N)),(.5+.45*cos(2*pi*k/N),.5+.45*sin(2*pi*k/N)))+
                      ((p,) if inner is None else (p1,p2)))
    return verts,F,UV

def line(P,w,h=None,step=.0025):
    a,V=resample(cat(P),step)
    return tubular(a,V,np.full(len(a),w),np.full(len(a),h if h is not None else w),36)

def revolve(P,x,y,N=116,close=False,grain=0.):
    def f(p,i):
        z,r=p;a=2*pi*i/N
        r+=grain*(sin(81*a+z*290)+.26*cos(47*a+z*133))
        return (x+r*cos(a),y+r*sin(a),z)
    return stack(P,f,N,close)

def mold(P,N=120,close=False):
    def f(p,i):
        z,W,D,yy=p;a=2*pi*i/N
        c=cos(a);s=sin(a)
        x=W*c*(1.+.08*sin(3*a)*c*c)
        y=D*s*(1.+.065*cos(4*a)+.02*s)+yy
        return x,y,z
    return stack(P,f,N,close)

def main_shell():
    return mold(((.054,.046,.055,.022),(.0585,.0535,.064,.0215),(.065,.0598,.072,.0202),
                 (.079,.0615,.0722,.021),(.098,.0585,.068,.024),(.112,.051,.0579,.025),
                 (.119,.039,.042,.0254),(.122,.020,.023,.026)))

def rim():
    return mold(((.048,.038,.048,.0215),(.0505,.046,.054,.0215),(.054,.050,.059,.022),
                 (.059,.0554,.064,.0215),(.0628,.0553,.065,.0211),(.065,.050,.059,.021)),N=120)

def palm():
    return mold(((.112,.030,.031,.047),(.116,.043,.044,.048),(.121,.042,.043,.048),
                 (.126,.038,.038,.047),(.132,.031,.029,.046),(.1348,.018,.019,.046)),N=104)

def grip():
    P=[(0.,-.018,.092),(0.,-.037,.114),(0.,-.057,.130),(0.,-.087,.135),
       (0.,-.122,.130),(0.,-.143,.114),(0.,-.149,.084),(0.,-.137,.066),(0.,-.120,.058)]
    a,V=resample(cat(P),.00128);u=a/a[-1]
    wa=.0141+.00855*sin(.3)+.0103*E(np.abs(u-.5)/.5)
    h=.0092+.0019*np.sin(pi*u)**2
    return tubular(a,V,wa,h,56)

def grip_pad():
    P=[(0.,-.045,.1235),(0.,-.057,.1300),(0.,-.088,.135),(0.,-.122,.1302),(0.,-.137,.120)]
    a,V=resample(cat(P),.00118);u=a/a[-1]
    j=.82+.18*np.sin(pi*u)**.48
    return tubular(a,V,j*(.0178+.0012*np.sin(pi*u)),j*(.0112+.00007*np.cos(80*pi*u)),48)

def bridge():
    P=[(0.,-.132,.061),(0.,-.111,.0615),(0.,-.091,.063),(0.,-.068,.0653),(0.,-.042,.0665)]
    a,V=resample(cat(P),.00163);u=a/a[-1]
    return tubular(a,V,.0229+.0183*E(u),.0102+.0029*E(u),60)

def tail():
    P=[(0.,-.146,.0613),(0.,-.135,.0590),(0.,-.116,.0578),(0.,-.104,.0585)]
    a,V=resample(cat(P),.00135);u=a/a[-1]
    return tubular(a,V,.016+.0102*np.sin(pi*u*.8)**.8,.0081+.0019*np.sin(pi*u),52)

def seal_shroud():
    # A non-functional, fixed ring: the actual decorative puck is separate.
    P=((.024,.0375),(.0258,.0361),(.0474,.03601),(.0533,.0348),
       (.0559,.0388),(.0551,.0435),(.050,.0482),(.041,.0491),(.031,.0473),
       (.0267,.0430),(.024,.0412))
    return revolve(P,0.,Y,124,True)

def upper_hub():
    return revolve(((.038,.017),(.0387,.0223),(.043,.0261),(.0515,.027),(.0552,.0253)),0.,Y,102)

def eccentric():
    # Static asymmetric silhouette only. Elliptic bronze cap centered between
    # the two visual axes; no dimensions here constitute a real mechanism.
    P=((.0165,.0144),(.0174,.0197),(.021,.0231),(.028,.0245),(.032,.0249),
       (.038,.023),(.0406,.016))
    return revolve(P,OFF,Y,104)

def eccentric_ring():
    P=((.0223,.0258),(.0234,.0251),(.025,.0249),(.0263,.02535),(.02668,.02612),
       (.0263,.02719),(.0249,.02746),(.0230,.02722),(.0223,.02658))
    return revolve(P,OFF,Y,112,True)

def interface():
    return revolve(((.0124,.009),(.0133,.018),(.015,.0213),(.0175,.0222),(.019,.0196)),OFF,Y,100)

def pad_base():
    P=((.0114,.027),(.0104,.0715),(.0109,.0731),(.0121,.07475),(.0146,.07405),(.0164,.0719),
       (.0175,.053),(.0184,.0268),(.0190,.0148))
    return revolve(P,OFF,Y,148)

def foam():
    P=((.00392,.061),(.00455,.067),(.006,.0728),(.0081,.0779),(.011,.0789),
       (.0128,.0765),(.0139,.0730),(.0144,.0639),(.0148,.0531))
    return revolve(P,OFF,Y,166,False,.000072)

def bonnet():
    # Single continuous fitted textile incl. raised front and gathered return.
    P=((.00350,.011),(.00329,.036),(.00330,.0649),(.00347,.0739),(.00465,.0778),(.00672,.0800),
       (.00940,.0810),(.01155,.0804),(.01359,.07915),(.01529,.0770),(.01643,.0746),
       (.01672,.0706),(.01617,.0688),(.01558,.0737),(.01461,.0758),(.01299,.0779),
       (.01160,.07911),(.00910,.07977),(.00762,.07865),(.00615,.07691),(.00518,.07332),
       (.00465,.0655),(.00462,.043),(.00459,.012))
    return revolve(P,OFF,Y,180,False,.000167)

def hem():
    return revolve(((.0139,.07555),(.01448,.0749),(.01574,.07422),(.01643,.0752),
                    (.01653,.07633),(.01612,.0771),(.01535,.07754),(.01442,.0771)),OFF,Y,160,True,.000072)

def piping():
    return revolve(((.0094,.0807),(.00977,.08039),(.01027,.0804),(.01079,.08073),
                    (.01083,.08121),(.0105,.08148),(.00993,.08153),(.0095,.08124)),
                   OFF,Y,146,True,.000059)

def flecks(j):
    rng=np.random.default_rng(387210+j)
    VV=[];FF=[];UU=[]
    for i in range(COUNTS[j]):
        a=2*pi*((i*.61803398875+rng.uniform(-.021,.021))%1);u=cos(a);v=sin(a)
        w=.07869*sqrt((i+.5)/COUNTS[j])
        thick=.000155+rng.uniform(0.,.0001)
        h=rng.uniform(.00162,.00338)
        t=np.linspace(0.,1.,8)
        tilt=rng.uniform(-.0020,.0020)
        if w<.071:
            x=OFF+w*u;y=Y+w*v;z=.00416
            P=np.stack((x+tilt*(t*.8+t*t*.2)*u+.00032*np.sin(t*2*pi)*v,
                        y+tilt*t*v+.00031*np.sin(t*pi)*u,z-h*np.sin(t*pi*.66)**1.26),axis=-1)
        else:
            r=.07857+h*np.sin(t*pi*.68)**1.15
            P=np.stack((OFF+r*u+tilt*t*v,Y+r*v-tilt*t*u,.00856+tilt*t+.00039*np.sin(t*pi)),axis=-1)
        wa=thick*(1.-.49*t*t)
        V,F,U=tubular(t,P,wa,wa*.85,6)
        k=len(VV);VV.extend(V);FF.extend(tuple(k+b for b in f) for f in F);UU.extend(U)
    return VV,FF,UU

def adorn(x,a):
    P=[]
    for t in np.linspace(0,1,5):
        P.append((x,.033+(a-.028)*E(t)+.013*t,.1158-.0196*t-.002*t*t))
    W=np.linspace(.00254,.00207,5)
    return tubular(np.linspace(0,1,5),np.asarray(P),W,W*.42,36)

def button():
    return revolve(((.1215,.006),(.1228,.0091),(.1259,.0093),(.1278,.0089),
                    (.129,.0076),(.1296,.0055)),0.,-.030,88)

def stud(x,y,z):
    return revolve(((z-.0023,.0022),(z-.0019,.00325),(z-.00057,.0045),(z+.00085,.00438),
                    (z+.00155,.0033)),x,y,52)

@lru_cache(maxsize=1)
def specs():
    P=[("Oatmeal curvilinear head enclosure",main_shell(),"warm",2),
       ("Juniper lower split skirt",rim(),"green",2),
       ("Deep muted clay anti-scuff upper palm",palm(),"clay",2),
       ("Rear raised genuinely open almond grip",grip(),"warm",2),
       ("Warm rubber dorsal palm overmold",grip_pad(),"dark",2),
       ("Split frame lower rear cradle",bridge(),"green",2),
       ("Sealed inert rear heel insert",tail(),"clay",2),
       ("Independent fixed underside shroud with central opening",seal_shroud(),"dark",0),
       ("Fixed recessed concentric cap",upper_hub(),"dark",2),
       ("Dry visibly off-center geometric bronze puck",eccentric(),"bronze",2),
       ("Fine honey tracing ring",eccentric_ring(),"bronze",0),
       ("Blind lightweight connection witness",interface(),"green",2),
       (DISC[0],pad_base(),"green",2),(DISC[1],foam(),"foam",2),
       (DISC[2],bonnet(),"cloth",2),(DISC[3],hem(),"dark",0),(DISC[4],piping(),"thread",0),
       ("Dormant dusty auburn thumb nub",button(),"clay",2),
       ("Left warm protective belly bead",stud(-.031,-.026,.0557),"bronze",2),
       ("Right warm protective belly bead",stud(.031,-.026,.0557),"bronze",2)]
    for j in range(2):
        P.append((FIB[j],flecks(j),("fiber","thread")[j],2*COUNTS[j]))
    for j in range(5):
        P.append((f"Closed bronze petal stamp {j+1}",adorn((j-2)*.0093,.026+j*.0024),"bronze",2))
    return tuple(P)

def materials(out):
    N=784;Y0,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    rng=np.random.default_rng(387)
    f=rng.normal(size=X.shape);g=rng.random(X.shape)
    wool=.013*f+.022*np.cos(2*pi*(X*157+.11*np.sin(2*pi*101*Y0))) * np.cos(2*pi*(Y0*121-.08*np.cos(2*pi*88*X)))
    foam=.013*f-.026*np.maximum(.08-g,0)**.24 + .006*np.cos(2*pi*(144*X+177*Y0))
    coat=.0056*f+.0032*np.cos(2*pi*(156*X+139*Y0))
    Pal=(("warm","Enamel warm barley polymer",(.400,.276,.153),.619,.1,coat),
         ("green","Spruce charcoal soft body base",(.089,.144,.108),.66,.07,None),
         ("clay","Warm cinnabar chestnut shell panels",(.361,.137,.075),.607,.07,None),
         ("dark","Roasted brown rubberized parts",(.108,.075,.056),.784,0.,None),
         ("bronze","Gentle brushed brass trace",(.379,.225,.117),.435,.64,None),
         ("foam","Soft muted apricot foam",(.261,.167,.105),.873,0.,foam),
         ("cloth","Milled heather oval pile woven ground",(.423,.305,.185),.851,0.,wool),
         ("fiber","Distinct oatmeal microfibre geometry",(.524,.402,.285),.886,0.,None),
         ("thread","Sparse caramel stitch slub",(.328,.205,.111),.818,0.,None))
    O.clear()
    for k,n,c,r,m,v in Pal:
        a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
        q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.18
        if v is not None:
            c=np.clip(np.asarray(c)[None,None,:]+v[:,:,None]*np.asarray((.99,.78,.59)),0.,1.).astype(np.float32)
            im=image_from_values("H387 "+k,c,out/(k+".png"),"sRGB")
            t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=im;t.interpolation="Linear"
            a.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
        O[k]=a

def assess(T,V,pose,over):
    h=T["Oatmeal curvilinear head enclosure"]
    k=T["Rear raised genuinely open almond grip"]
    g=T["Split frame lower rear cradle"]
    P=T["Independent fixed underside shroud with central opening"]
    U="Fine honey tracing ring";Z="Dry visibly off-center geometric bronze puck"
    CF="Fixed recessed concentric cap"
    gripr=0;sh=0;checks=0;fit=0
    for y in np.linspace(-.112,-.063,17):
        for z in np.linspace(.085,.1085,13):
            if any(t.ray_cast((-.078,y,z),(1,0,0),.156)[0] is not None for t in (h,k,g)):
                raise ValueError(("expected open hand aperture in true head bridge",y,z))
            gripr+=1
        if k.ray_cast((0.,y,.18),(0.,0.,-1.),.08)[0] is None:
            raise ValueError(("missing bridge positive control",y))
    for a in np.linspace(0.,2*pi,96,endpoint=False)+.0048:
        W=(cos(a),sin(a),0.)
        r=P.ray_cast((0.,Y,.0304),W,.061)[3]
        if r is None or not .03547<r<.03635:raise ValueError(("actual stationary under collar opening",a,r))
        sh+=1
        for n in (Z,CF):
            q=V[n]
            bb=.5*(q.max(0)+q.min(0))
            if not (abs(bb[1]-Y)<.00008 and abs(bb[0]-(OFF if n==Z else 0.))<.000024):
                raise ValueError(("true different-looking static axes",n,bb))
    for t in np.linspace(0.,2*pi,24,endpoint=False):
        for n in (U,Z,DISC[0]):
            a=pose(n,t)
            if P.overlap(a):raise ValueError(("puck or pad touching stationary shroud in illustrative pose",n,t))
            checks+=1
    for z,lo,hi in ((.0079,.07862,.07908),(.0058,.07538,.07588),(.0052,.07315,.07366)):
        for a in np.linspace(0.,2*pi,71,endpoint=False):
            W=(cos(a),sin(a),0.)
            q=T[DISC[2]].ray_cast((OFF,Y,z),W,.087)[3]
            if q is None or not lo<q<hi:raise ValueError(("true elastic bonnet return",a,z,q))
            fit+=1
    roots=0;span=[]
    for j,n in enumerate(FIB):
        p=V[n]
        if len(p)<COUNTS[j]*35:raise ValueError(("declared geometric pile tufts lost",n))
        roots+=int((p[:,2]>.00355).sum())
        rr=np.hypot(p[:,0]-OFF,p[:,1]-Y)
        wide=max(rr);lo=float(p[:,2].min())
        if not (.08168<wide<.08240 and .00040<lo<.00140):
            raise ValueError(("absent fiber envelope",n,wide,lo))
        span.append(wide)
    for a,b in (("Rear raised genuinely open almond grip","Oatmeal curvilinear head enclosure"),
                ("Split frame lower rear cradle","Rear raised genuinely open almond grip"),
                ("Independent fixed underside shroud with central opening","Juniper lower split skirt"),
                ("Dry visibly off-center geometric bronze puck","Fixed recessed concentric cap"),
                (DISC[0],"Blind lightweight connection witness"),(DISC[1],DISC[0]),
                (DISC[2],DISC[1]),(DISC[3],DISC[2]),(DISC[4],DISC[2])):
        if not over(a,b):raise ValueError(("appearance geometry unexpectedly unseated",a,b))
    return {"true_open_grip_rays":gripr,"full_fixed_collar_bore_rays":sh,"eccentric_center_offset_mm":OFF*1e3,
            "isolated_stylized_orbital_pose_bounds":checks,"elastic_bonnet_return_hits":fit,"bonnet_yarn_components":sum(COUNTS),
            "buried_pile_vertex_witnesses":roots,"externally_visible_pad_diameter_mm":2e3*max(span)}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H387 coaxial and longitudinal surface UV")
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

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def move(angle):
    return Matrix.Translation((0.,Y,0.)) @ Matrix.Rotation(angle,4,"Z") @ Matrix.Translation((0.,-Y,0.))

def posed(o,a):
    M=move(a)@o.matrix_world
    return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def audit_mesh(o,fmt):
    b=bmesh.new()
    b.from_mesh(o.data)
    if fmt!="glb":
        return b
    # glTF splits display normals and UVs into vertex records. Blender's
    # importer only rejoins position+normal. Check canonical geometric
    # connectivity position-exactly without altering the rendered mesh/UVs.
    representative={};mapping={};ix={}
    for v in b.verts:
        p=tuple(v.co)
        if not all(np.isfinite(p)):
            raise ValueError(f"non-finite GLB position in {o.name}")
        q=representative.get(p)
        if q is None:
            representative[p]=v
            ix[v]=len(representative)-1
        else:
            mapping[v]=q
            ix[v]=ix[q]
    faces=set();edge={}
    for face in b.faces:
        f=tuple(ix[v] for v in face.verts)
        key=tuple(sorted(f))
        if len(set(f))!=len(f) or key in faces:
            raise ValueError(f"collapsed or duplicated geometric GLB face in {o.name}")
        faces.add(key)
        for a,c in zip(f,f[1:]+f[:1]):
            h=(min(a,c),max(a,c))
            n,w=edge.get(h,(0,0))
            edge[h]=(n+1,w+(1 if a<c else -1))
    if any(v!=(2,0) for v in edge.values()):
        raise ValueError(f"geometric GLB seam not closed or inconsistently wound in {o.name}")
    if mapping:
        bmesh.ops.weld_verts(b,targetmap=mapping)
        if len(b.verts)!=len(representative) or len(b.faces)!=len(faces) or len(b.edges)!=len(edge):
            raise ValueError(f"exact GLB adjacency restoration changed geometry in {o.name}")
    return b

def audit(out,fmt):
    _,OB=load(out,fmt);target={n:k for n,g,m,k in specs()}
    if set(OB)!=set(target):raise ValueError(f"expected isolated polisher morphology: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid decorative polisher piece {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (157.<dm[0]<173. and 258.<dm[1]<282. and 140.<dm[2]<150.):
        raise ValueError(f"unexpected furniture-polisher envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda n,t:posed(OB[n],t),lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated polisher parts or three packed surface maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Unpowered dry shape, no electrical parts, performance, testing of motion or mechanical specifications."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original inert home furniture-polisher appearance. Closed sculpted housing, no battery, motor or wiring; independently depicted dry off-center shape and fitted textile foam pad."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view=="orbit":
        M=Matrix.Translation((.109,-.014,.009))
        for k in DISC:
            OB[k].matrix_world=M@OB[k].matrix_world
    elif view=="pile":
        M=Matrix.Translation((0.,0.,.088))@Matrix.Rotation(1.18,4,"Y")
        for o in OB.values():o.matrix_world=M@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.00023
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.274,-.255,.209),(.004,-.025,.066),.307,.875,-2.18,.207),
       "orbit":((.287,.163,.119),(.058,.015,.042),.310,.874,-2.28,.203),
       "pile":((-.250,.198,.240),(.043,.030,.088),.207,.84,-2.30,.157),
       "heel":((-.168,-.223,.170),(0.,-.088,.092),.192,.91,-2.15,.149)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"];k.inputs["Strength"].default_value=.13
    k.inputs["Color"].default_value=(.241,.203,.169,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.1,-.72,.92);l.data.energy=484*side;l.data.size=.79*s0;l.data.size_y=.41*s0;l.data.color=(1.,.914,.832)
        elif l.location.y>0:
            o=(.75,.96,.80);l.data.energy=381*side;l.data.size=.72*s0;l.data.size_y=.43*s0;l.data.color=(.876,.940,1.)
        else:
            o=(1.13,-.43,.45);l.data.energy=158*side;l.data.size=.73*s0;l.data.size_y=.47*s0;l.data.color=(1.,.937,.867)
        if view=="pile":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","orbit","pile","heel"),default="hero")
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
