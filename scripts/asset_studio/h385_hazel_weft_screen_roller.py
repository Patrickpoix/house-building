"""Hazel Weft | H385 original screen cleaner with distinct backing roller.

Blender 5.2.3. Model-focused dry prop; counter-roller, removable textile
sleeve and separate axles are physically represented. No efficacy or fit claim.
"""
from pathlib import Path
from math import sin,cos,pi
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H385"
REFS=("https://www.handycrown.jp/HCPIS/Hcps/hcp_view/804 ; "
      "https://www.sanikleen.co.jp/hs/products/screendoorroller/ ; "
      "https://patents.google.com/patent/JP3040332U/en (separate backing concept only)")
MAIN=(0.,.045,.021,.073)
BACK=(.205,.024,.015,.068)
USE_MAIN=(0.,0.,.0334)
USE_BACK=(-.205,.021,.0024)
PLANE=.03335
O={}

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




def cylinder(P,c,N=96,close=True):
    x,y,z,_=c
    return around_x([(x+a,r) for a,r in P],y,z,N,close)

def barrel(c,back=False):
    _,_,_,w=c
    r=.01126 if back else .01336
    return cylinder(((-w,.00427),(-w+.0008,.004195),(w-.0008,.004195),(w,.00427),
                     (w,r-.0019),(w-.00065,r-.00063),(w-.0015,r),
                     (-w+.0015,r),(-w+.00065,r-.00063),(-w,r-.0019)),c)

def sleeve(c,back=False):
    _,_,_,w=c
    inside=.01141 if back else .01352;base=.01464 if back else .01630
    h=w-.0027
    if back:
        x=np.linspace(-h+.0017,h-.0017,41)
        arc=tuple((float(a),float(base+.00063*(1-(a/h)**2))) for a in x[::-1])
    else:
        x=np.linspace(-h+.0017,h-.0017,69)
        arc=tuple((float(a),float(base+.00014*cos(pi*a/h)**2+.00009*cos(2*pi*a/.0078))) for a in x[::-1])
    return cylinder(((-h,inside+.0006),(-h+.00061,inside),(h-.00061,inside),(h,inside+.0006),
                    (h,base-.0017),(h-.00042,base-.00068),*arc,
                    (-h+.00042,base-.00068),(-h,base-.0017)),c,118)

def washer(c,side):
    _,_,_,w=c
    P=[(w+.0006,.00381),(w+.0020,.00381),(w+.00248,.00433),
       (w+.00248,.00814),(w+.0019,.0088),(w+.00078,.0088),(w+.0006,.00828)]
    return cylinder([(side*x,r) for x,r in P],c,64)

def axle(c):
    _,_,_,w=c;h=w+.01125
    return cylinder(((-h,.00323),(-h+.0005,.00366),(h-.0005,.00366),(h,.00323)),c,80,False)

def hinges(c,side):
    _,_,_,w=c
    P=[(w+.00306,.00420),(w+.00372,.00389),(w+.0091,.00389),(w+.00973,.00420),
       (w+.00973,.00918),(w+.00852,.01015),(w+.00462,.01015),(w+.00306,.00934)]
    return cylinder([(side*x,r) for x,r in P],c,72)

def cap(c,side):
    _,_,_,w=c
    P=[(w+.00989,.00534),(w+.01022,.00656),(w+.01086,.00704),
       (w+.01156,.00701),(w+.01220,.00661),(w+.01264,.0054)]
    return cylinder([(side*x,r) for x,r in P],c,72,False)

def yoke(c,side,back=False):
    x,y,z,w=c
    P=[(x+side*(w+.0067),y-.0072,z),
       (x+side*(w+.0056),y-.0298,z+.0034),
       (x+side*(w-.0001),y-.0474,z+.0058),
       (x+side*(w-.0227),y-.0642,z+.0073),
       (x+side*.024,y-.0730,z+.0087),
       (x+side*.0088,y-.080,z+.0091),
       (x+side*.0049,y-.090,z+.0095)]
    a,V=resample(cat(P),.00139)
    k=E(a/a[-1])
    w1=(.0045+(.0033 if not back else .0026)*k)
    h=.0057+.00051*k
    return tubular(a,V,w1,h,40)

def grip(c,back=False):
    x,y,z,w=c
    l=.103 if back else .137
    P=[(x,y-.0868,z+.0095),(x,y-.107,z+.0083),(x+.001,y-.130,z+.0058),
       (x,y-(.0868+.50*l),z+.0021),(x-.0016,y-(.0868+.75*l),z-.0010),
       (x-.001,y-(.0868+l),z-.0033)]
    a,V=resample(cat(P),.00165);u=a/a[-1]
    C=E(u/.27)
    Wa=(.0096+(.0077 if not back else .0036)*C-.0031*E((u-.69)/.31))
    Ha=(.0075+.0036*C-.0019*E((u-.76)/.24))
    roundcap=1-.21*E((u-.944)/.056)
    return tubular(a,V,Wa*roundcap,Ha*roundcap,64)

def trim(c):
    x,y,z,w=c
    a,V=resample(cat([(x,y-.082,z+.0095),(x,y-.085,z+.0095),(x,y-.094,z+.0094)]),.0007)
    u=E(a/a[-1]);wa=.0103+.0002*u;ha=.00785+.0007*u
    return tubular(a,V,wa,ha,64)

FIB=("Cream twist loops / chalk","Sisal-like curls / linen tan","Warm copper small accent yarn")
STRANDS=(2840,1120,408)

def pile(c,j):
    rng=np.random.default_rng(38532+9*j)
    x0,y0,z0,_=c
    VV=[];FF=[];UU=[]
    for k in range(STRANDS[j]):
        x=x0+rng.uniform(-.06909,.06909)
        a=(2*pi*(k*.618033988749895+rng.uniform(-.023,.023)))%(2*pi)
        q=rng.uniform(.0174,.02055)
        m=rng.uniform(-.00215,.00215)
        f=rng.uniform(.00023,.00064)
        orbit=rng.uniform(-.088,.088)
        P=[]
        for t in np.linspace(0.,1.,8):
            # Hooked split yarn; buried at base, almost weightless rounded ends.
            r=.01583+(q-.01583)*(sin(t*pi*.68)**1.38)
            th=a+orbit*t+.021*sin(t*4.1+k*.042)
            P.append((x+m*t+f*sin(2*pi*t),y0+r*cos(th),z0+r*sin(th)))
        W=(.000126+.000057*rng.random())*(1.-.56*np.linspace(0.,1.,8)**2)
        v,f,u=tubular(np.linspace(0.,1.,8),np.array(P),W,W*.81,6)
        h=len(VV);VV.extend(v);FF.extend(tuple(i+h for i in n) for n in f);UU.extend(u)
    return VV,FF,UU

@lru_cache(maxsize=1)
def specs():
    Q=[]
    for pre,c,back in (("Cleaner",MAIN,False),("Backing",BACK,True)):
        Q.extend(((pre+" palm handle",grip(c,back),"wood" if not back else "green",2),
                  (pre+" neck collar",trim(c),"rust" if not back else "clay",2),
                  (pre+" stationary through axle",axle(c),"steel",2),
                  (pre+" annular drum with through bore",barrel(c,back),"green" if not back else "rust",0),
                  (pre+" smooth crowned support sleeve" if back else pre+" detachable looped textile sleeve",
                   sleeve(c,back),"back" if back else "textile",0)))
        for s,side in ((" left",-1),(" right",1)):
            Q.extend(((pre+" forged offset fork"+s,yoke(c,side,back),"rust" if not back else "green",2),
                      (pre+" full axle eye"+s,hinges(c,side),"rust" if not back else "green",0),
                      (pre+" visible thrust washer"+s,washer(c,side),"brass",0),
                      (pre+" end button"+s,cap(c,side),"brass" if not back else "clay",2)))
    for j in range(len(STRANDS)):
        Q.append(("Cleaner "+FIB[j],pile(MAIN,j),("chalk","flax","copper")[j],2*STRANDS[j]))
    return tuple(Q)

def palette():
    return {"wood":("Amber hazel with fine straight grain",(.364,.186,.084),.51,.0),
            "rust":("Warm baked ochre powder coat",(.400,.129,.067),.598,.09),
            "green":("Muted deep eucalyptus cast composite",(.092,.159,.116),.648,.09),
            "steel":("Muted graphite axial steel",(.250,.244,.222),.54,.73),
            "brass":("Antique satin honey brass accents",(.375,.220,.097),.398,.67),
            "clay":("Burnt honey cork-ceramic detail",(.322,.152,.077),.724,.07),
            "back":("Dense smoke-green non-pile backing elastomer",(.108,.181,.145),.782,.0),
            "textile":("Dark toasted flax woven sleeve ground",(.334,.235,.147),.84,.0),
            "chalk":("Warm muted oat twist yarn",(.496,.376,.252),.85,.0),
            "flax":("Flax and caramel twist yarn",(.367,.252,.135),.87,.0),
            "copper":("Sparse dark copper spacer yarn",(.298,.126,.073),.88,.0)}

def materials(out):
    N=768
    Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    rng=np.random.default_rng(4385)
    knots=(.086*sin(1.1)+.045*np.sin(6*Y)+.017*np.sin(22*Y))
    h=2*pi*(X+knots)
    grain=.024*np.sin(40*h+.69*np.sin(Y*7.9))+.018*np.sin(95*h+.44*np.cos(Y*10))+.006*rng.normal(size=X.shape)
    u=2*pi*(232*X+.095*np.sin(2*pi*117*Y));v=2*pi*(154*Y+.08*np.cos(2*pi*107*X))
    weave=.027*np.cos(u)*np.cos(v)+.013*np.cos(u)+.0065*rng.normal(size=X.shape)
    finish=.0061*rng.normal(size=X.shape)+.00215*np.cos(2*pi*(X*178+Y*188))
    O.clear()
    for k,(n,c,r,m) in palette().items():
        a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"]
        q.inputs["Base Color"].default_value=(*c,1.);q.inputs["Roughness"].default_value=r
        q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.2
        if k in ("wood","textile","back"):
            w={"wood":grain,"textile":weave,"back":finish}[k]
            C=np.clip(np.asarray(c)[None,None,:]+w[:,:,None]*np.asarray((1.,.74,.53)),0.,1.).astype(np.float32)
            img=image_from_values("H385 "+k,C,out/(k+".png"),"sRGB")
            t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear"
            a.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
        O[k]=a

def assess(T,V):
    bores=0;root=0;rotation=0;washers=0;rest=[]
    for pre,c,back in (("Cleaner",MAIN,False),("Backing",BACK,True)):
        x,y,z,w=c
        head=pre+(" smooth crowned support sleeve" if back else " detachable looped textile sleeve")
        drum=T[pre+" annular drum with through bore"];p=T[pre+" stationary through axle"]
        for a in np.linspace(0.,2*pi,63,endpoint=False)+.0067:
            D=np.array((0.,cos(a),sin(a)));B=np.array((0.,y,z));e=np.array((1.,0.,0.))
            for i in (-.78,-.48,-.21,.17,.4,.74):
                C=B+e*(x+i*w);axis=(C+.0001*D)
                hit,_,_,d=drum.ray_cast(tuple(axis),tuple(D),.01)
                spin,_,_,b=p.ray_cast(tuple(axis),tuple(D),.01)
                if hit is None or spin is None or not .00048<d-b<.00058:raise ValueError((pre,"axle running bore",i,a,d,b))
                bores+=1
                if T[head].ray_cast(tuple(axis),tuple(D),.025)[0] is None:
                    raise ValueError((pre,"skin absent",i,a))
            for j in (-1,1):
                side=" left" if j<0 else " right"
                k=x+j*(w+.0013)
                r=T[pre+" visible thrust washer"+side].ray_cast(tuple(B+e*k),tuple(D),.012)[3]
                if r is None or not .00379<r<.00384:raise ValueError((pre,"through washer",r))
                washers+=1
        for a in np.linspace(0.,2*pi,22,endpoint=False):
            off=.000037;U=np.asarray(V[head])-np.asarray((x,y,z))
            Q=np.array(((1,0,0),(0,cos(a),-sin(a)),(0,sin(a),cos(a))))
            Q=U@Q.T
            if not (np.max(abs(Q[:,0]))<w-.00243 and
                    np.min(np.linalg.norm(Q[:,1:],axis=1))>(.01136 if back else .01347)+off):
                raise ValueError((pre,"registered annular sleeve",a))
            rotation+=1
        v=np.vstack([g for n,g in V.items() if n.startswith(pre)])
        rest.append(float(v[:,2].min()))
    for j,name in enumerate(FIB):
        v=V["Cleaner "+name]
        rr=np.hypot(v[:,1]-MAIN[1],v[:,2]-MAIN[2])
        if not (len(v)>=STRANDS[j]*38 and .01561<rr.min()<.01589 and .0199<rr.max()<.02083):
            raise ValueError((name,"seated and protruding pile",float(rr.min()),float(rr.max()),len(v)))
        root+=int(np.sum(rr<.01598))
    fy=MAIN[1];x=np.linspace(-.0605,.0605,97)
    upper=V["Backing smooth crowned support sleeve"]
    upper=upper[np.abs(upper[:,1]-BACK[1])<.0006,2].max()+USE_BACK[2]
    P=np.vstack([V["Cleaner "+n] for n in FIB])
    lower=P[(np.abs(P[:,1]-fy)<.001),2].min()+USE_MAIN[2]
    physicalB=(PLANE-upper)*1000;physicalC=(lower-PLANE)*1000
    if not (0.2<physicalB<2.1 and .08<physicalC<1.9 and min(rest)>-.001 and max(rest)<.007):
        raise ValueError(("opposing contact-stage registered planes",physicalB,physicalC,rest))
    samples=0
    for i in x:
        k=T["Backing smooth crowned support sleeve"].ray_cast((float(i+BACK[0]),BACK[1],BACK[2]),(0,0,1),.027)[3]
        if k is None or not .01139<k<.01146:raise ValueError(("backing continuous counterface",i,k))
        samples+=1
    return {"running_axle_bore_rays":bores,"shaft_washer_opening_rays":washers,
            "independent_free_roll_angle_checks":rotation,"continuous_counterface_sections":samples,
            "yarn_components":sum(STRANDS),"buried_yarn_root_vertices":root,
            "posed_clear_counterface_to_mesh_mm":round(physicalB,5),
            "posed_clear_display_only_cleaning_head_to_mesh_mm":round(physicalC,5),
            "table_rest_minimum_per_tool_mm":[round(v*1000,5) for v in rest]}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H385 axis-registered wood, rib, and cloth UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected paired window screen tools: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid screen cleaner component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (364.<dm[0]<389. and 238.<dm[1]<252. and 38.<dm[2]<46.):
        raise ValueError(f"unexpected paired roller envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated roller pieces or three packed surface maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Original dry digital screen-cleaning pair. No cleaner performance, compatibility or operating advice; mesh swatch solely photography."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original backed window-mesh cleaning pair. Real guided idle axles; looped fabric primary sleeve and visibly distinct smooth backing roller. Dry analog appearance, no efficacy claims."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def sample_panel():
    # Pure photographic dry swatch; never built or exported with the product.
    Z=PLANE;W=.102;Y0=-.056;Y1=.126;gap=.00212
    ids=(("swatch charcoal warp",(.135,.158,.147),.781,.17),
         ("swatch walnut edge",(.194,.114,.066),.619,.03))
    for k,c,r,m in ids:
        a=bpy.data.materials.new(k);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
        q.inputs["Metallic"].default_value=m;q.inputs["Roughness"].default_value=r;O[k]=a
    G=[]
    for j,x in enumerate(np.arange(-W,W,gap)):
        G.append((f"photo warp {j+1}",(x,Y0,Z+.000072),(x,Y1,Z+.000072),.000087))
    for j,y in enumerate(np.arange(Y0,Y1,gap)):
        G.append((f"photo weft {j+1}",(-W,y,Z-.000072),(W,y,Z-.000072),.000087))
    for j,x in enumerate((-.108,.108)):
        G.append((f"photo warm outer x rail {j+1}",(x,Y0-.007,Z),(x,Y1+.006,Z),.0055))
    for j,y in enumerate((Y0-.006,Y1+.006)):
        G.append((f"photo warm outer y rail {j+1}",(-.108,y,Z),(.108,y,Z),.0055))
    S=[[],[],[]]
    for n,A,B,r in G[:-4]:
        a=np.asarray(A);b=np.asarray(B);u=np.linspace(0,1,3)
        V,F,U=tubular(u,(1.-u[:,None])*a+u[:,None]*b,
                      np.full(3,r),np.full(3,r),8);j=len(S[0])
        S[0].extend(V);S[1].extend(tuple(k+j for k in f) for f in F);S[2].extend(U)
    model("photo open warp and weft / not exported",tuple(S),"swatch charcoal warp",None)
    for n,A,B,r in G[-4:]:
        a=np.asarray(A);b=np.asarray(B);u=np.linspace(0,1,9)
        w=r*(.7+.3*np.sin(pi*u)**.32)
        g=tubular(u,(1.-u[:,None])*a+u[:,None]*b,w,w*.64,20)
        model(n,g,"swatch walnut edge",None)

def stage(OB,view):
    if view!="mesh":return
    for n,o in OB.items():
        m=Matrix.Translation(USE_MAIN if n.startswith("Cleaner") else USE_BACK)
        o.matrix_world=m@o.matrix_world
    sample_panel();bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.00142
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.363,-.405,.505),(.099,-.082,.017),.463,.875,-2.16,.292),
       "pile":((.148,.180,.130),(.048,.042,.022),.112,.86,-2.34,.090),
       "mesh":((.408,.145,.229),(.005,-.012,.037),.345,.88,-2.28,.241),
       "axis":((-.221,.121,.083),(-.078,.036,.019),.109,.94,-2.22,.106)}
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
    p.add_argument("--view",choices=("hero","pile","mesh","axis"),default="hero")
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
