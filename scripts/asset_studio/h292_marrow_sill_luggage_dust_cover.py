"""Marrow Sill | H292 standalone fitted suitcase dust cover, not a suitcase.

A muted juniper textile hood with an original biscuit-and-brick weave panel,
pierced access for the carry grip, side handle and both trolley uprights.
Open bottom, underbody webbing closure and four bound apertures are actual
geometry. The demonstration suitcase is photography only and never exported.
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

ID="H292"
REFS=("https://www.awaytravel.com/products/fabric-luggage-cover-medium ; "
      "https://shop.samsonite.com/accessories/printed-luggage-cover---m/77998XXXX.html ; "
      "https://www.awaytravel.com/products/clear-luggage-cover-carry-on")
O={}
BODY="01 Continuous tailored hollow textile with open lower mouth"
LAP="07 Fore underbody closure webbing tongue"
TAIL="08 Rear return saddle and short closure strap"
PATCH="09 Face-down overlap closure pad"
LABEL="10 Soft embossed maker patch with no imitation logo"
H=(.204,.133,.261)
DZ=.316
PORTS=((2,-.083,.083,-.048,.030,"carry"),
       (2,-.102,-.067,.058,.103,"rail left"),
       (2,.067,.102,.058,.103,"rail right"),
       (0,-.052,.039,.064,.212,"side"))
RIMS=("02 Bound top carry opening","03 Bound left trolley aperture","04 Bound right trolley aperture",
      "05 Bound side carry opening","06 Doubled lower wheel-clear mouth piping")
WHEEL_X=.147
WHEEL_Y=.090

def axes(a):
    return ((1,2),(0,2),(0,1))[a]

def grid(a):
    Q={-H[a],H[a],0.,-H[a]+.027,H[a]-.027,-H[a]+.045,H[a]-.045}
    for d,c0,c1,e0,e1,_ in PORTS:
        u,v=axes(d)
        if a==u:Q.update((c0,c1))
        if a==v:Q.update((e0,e1))
    Q=sorted(Q)
    L=[]
    for a,b in zip(Q,Q[1:]):
        L.extend(np.linspace(a,b,max(1,int(np.ceil((b-a)/.011))),endpoint=False).tolist())
    return [*L,Q[-1]]

def fold(p,layer):
    q=np.asarray(p,dtype=float).copy()
    for d,c0,c1,e0,e1,_ in PORTS:
        if q[d]!=H[d]:continue
        u,v=axes(d)
        # A tailored clipped return at each actual boundary corner. The
        # rest of the continuous grid and all adjacent panels stay shared.
        if q[u] in (c0,c1) and q[v] in (e0,e1):
            q[u]+=.0022*np.sign((c0+c1)*.5-q[u])
            q[v]+=.0022*np.sign((e0+e1)*.5-q[v])
            break
    r=.029
    c=np.clip(q,-np.asarray(H)+r,np.asarray(H)-r)
    m=q-c
    # Do not round a nonexistent bottom face.
    if q[2]<-H[2]+r:
        m[2]=0.;c[2]=q[2]
    n=np.linalg.norm(m)
    if n<=0:raise ValueError("point must lie on the working skin")
    u=m/n
    x,y,z=q
    a=z/H[2]
    w=.00065*sin(34*x+13*z)*cos(16*z-10*y)
    w+=.0021*(1.-abs(a))**2*sin(25*x+11*z)*cos(3.8*z+4*y)
    w+=.0023*np.exp(-((a+.94)/.14)**2)*sin(58*x+31*y)
    m=c+u*(r+w+layer*.00076)
    m[0]+= .0030*a+.0012*np.sin(6*a)
    m[1]+= .0019*a-.00065*np.sin(7*a)
    m[2]+= DZ
    return tuple(m)

def chart(d,sg,p):
    a,b=axes(d)
    u=(p[a]+H[a])/(2*H[a]);v=(p[b]+H[b])/(2*H[b])
    S={(1,-1):(.04,.413,.057,.935),(1,1):(.04,.413,.057,.935),
       (0,-1):(.443,.670,.057,.935),(0,1):(.443,.670,.057,.935),
       (2,1):(.708,.964,.063,.935)}
    x,X,y,Y=S[d,sg]
    return x+(X-x)*u,y+(Y-y)*v

@lru_cache(maxsize=1)
def shell():
    Q=[grid(i) for i in range(3)];I={};V=[];F=[];U=[];B={}
    for d,sg in ((0,-1),(0,1),(1,-1),(1,1),(2,1)):
        a,b=axes(d)
        for x,X in zip(Q[a],Q[a][1:]):
            for y,Y in zip(Q[b],Q[b][1:]):
                if sg==1 and any(d==axis and c0<(x+X)/2<c1 and e0<(y+Y)/2<e1
                                for axis,c0,c1,e0,e1,_ in PORTS):
                    continue
                reg=[(x,y),(X,y),(X,Y),(x,Y)]
                if np.sign(sg)!=(-1 if d==1 else 1):reg.reverse()
                T=[];W=[]
                for u,v in reg:
                    q=[0.]*3;q[d]=sg*H[d];q[a]=u;q[b]=v;q=tuple(q)
                    if q not in I:I[q]=len(V);V.append(q)
                    T.append(I[q]);W.append(chart(d,sg,q))
                F.append(tuple(T));U.append(tuple(W))
                for i,j in zip(T,T[1:]+T[:1]):
                    k=(min(i,j),max(i,j))
                    if k not in B:B[k]=(i,j)
                    else:
                        if B[k]!=(j,i):raise ValueError("tailored panels lost their co-oriented seam")
                        B[k]=None
    E={e[0]:e[1] for e in B.values() if e is not None}
    K=len(V);C=[fold(v,i) for i in (1,-1) for v in V]
    f=list(F);u=list(U)
    for p,uv in zip(F,U):
        f.append(tuple(i+K for i in p[::-1]));u.append(tuple((.910+.050*q[0],.111+.142*q[1]) for q in uv[::-1]))
    R={}
    while E:
        p=next(iter(E));i=p;A=[]
        while True:
            A.append(i);j=E.pop(i)
            f.append((j,i,K+i,K+j));u.append(((.904,.971),(.924,.971),(.924,.982),(.904,.982)))
            i=j
            if i==p:break
        L=np.asarray([V[j] for j in A]);m=L.mean(axis=0)
        if L[:,2].max()<-H[2]+.00001:k=4
        else:
            k=min(range(4),key=lambda j:np.linalg.norm(m[list(axes(PORTS[j][0]))]-
                  np.asarray(((PORTS[j][1]+PORTS[j][2])*.5,(PORTS[j][3]+PORTS[j][4])*.5)))+
                  (0. if abs(m[PORTS[j][0]]-H[PORTS[j][0]])<1e-8 else 10.))
        if k in R:raise ValueError("merged cutout")
        R[k]=([fold(V[j],0) for j in A],[V[j] for j in A])
    if set(R)!=set(range(5)):raise ValueError("expected four cutouts and an open bottom")
    return (C,f,u),R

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

def pipe(P,axis,w,h,closed,N=20):
    P=np.asarray(P,dtype=float)
    if closed:t=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0)
    else:t=np.gradient(P,axis=0)
    t/=np.linalg.norm(t,axis=1)[:,None]
    a=np.cross(t,np.asarray(axis,dtype=float));a/=np.linalg.norm(a,axis=1)[:,None]
    b=np.cross(t,a)
    return stack(tuple(range(len(P))),lambda j,i:tuple(P[j]+w*cos(2*pi*i/N)*a[j]+h*sin(2*pi*i/N)*b[j]),N,closed)

def rim(k,L):
    P=np.asarray(L[0])
    # The collar follows every boundary vertex, not an explanatory decal.
    a=np.eye(3)[2 if k==4 else PORTS[k][0]]
    if k==4:return pipe(P,a,.00320,.0040,True,18)
    return pipe(P,a,.00255,.00228,True,18)

def quilt(k):
    y=np.linspace(-.093,.093,44)
    if k==0:
        # Front throat threads across the open underside, clasp faces down.
        p=np.asarray([(.016,t,.047+.020*((abs(t+.006)/.142)**5)) for t in np.r_[np.linspace(-.138,-.095,15,endpoint=False),y]])
        return pipe(p,(0,0,1),.0234,.00155,False,28)
    p=np.asarray([(.016,t,.0500+.0185*((abs(t-.002)/.134)**5)) for t in np.linspace(.057,.139,38)])
    return pipe(p,(0,0,1),.0230,.00150,False,28)

def corner(W,H,r,i,N):
    r=min(r,W*.94,H*.94)
    q=(i//N)%4;a=pi*.5*(q+(i%N)/(N-1))
    return ((W-r)*(1 if q in (0,3) else -1)+r*cos(a),(H-r)*(1 if q in (0,1) else -1)+r*sin(a))

def block(x,y,P,N=16):
    return stack(P,lambda p,i:(lambda a,b:(x+a,y+b,p[0]))(*corner(p[1],p[2],p[3],i,N)),4*N,False)

def patch():
    return block(.016,.079,((.0443,.021,.011,.0035),(.0456,.023,.0125,.0037),
                        (.0492,.023,.0125,.0037),(.0501,.021,.011,.0033)))

def label():
    q=block(.101,.226,((.1270,.035,.017,.008),(.1297,.038,.019,.009),
                    (.1331,.038,.019,.009),(.1352,.035,.017,.008)))
    # z of this manufactured patch was its projection height; install it
    # directly in the front panel coordinates without a baked transform.
    return [(x,-z,y+.132) for x,y,z in q[0]],q[1],q[2]

def welt(s):
    P=[]
    for z in np.linspace(-.232,.211,79):
        p=np.asarray(fold((s*.163,-H[1],z),1));p[1]-=.00066;P.append(p)
    return pipe(P,(0,1,0),.00105,.00115,False,12)

def stitch(s):
    P=[];F=[];U=[]
    for z in np.linspace(-.190,.182,58):
        x=s*.172
        w=np.asarray([fold((x,-H[1],z+t),1) for t in (-.00146,-.00073,0.,.00073,.00146)])
        w[:,1]-=(.00016,.00047,.00068,.00047,.00016)
        a,b,c=pipe(w,(0,1,0),.00051,.00039,False,10)
        j=len(P);P.extend(a);F.extend(tuple(j+i for i in f) for f in b);U.extend(c)
    return P,F,U

@lru_cache(maxsize=1)
def specs():
    g,L=shell()
    G=[(BODY,g,"fabric",-6)]
    G.extend((n,rim(k,L[k]),"hem" if k==4 else "binder",0) for k,n in enumerate(RIMS))
    G.extend(((LAP,quilt(0),"tab",2),(TAIL,quilt(1),"tab",2),(PATCH,patch(),"closure",2),(LABEL,label(),"mark",2)))
    for k in (-1,1):
        G.append((f"11 Tailored panel piping side {k+2}",welt(k),"binder",2))
        G.append((f"12 Separate warm chain stitches side {k+2}",stitch(k),"thread",116))
    return tuple(G)

def materials(out):
    N=1152;v,u=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(292)
    n=rng.normal(size=u.shape)*.0045
    weave=.0071*np.sin(pi*2*(248*u+.31*np.sin(2*pi*211*v)))+.0091*np.cos(pi*2*(214*v+.34*np.cos(2*pi*251*u)))+n
    f=(u-.04)/.373;h=(v-.057)/.878
    panel=(u>=.036)&(u<=.417)&(v>.047)&(v<.946)
    side=(u>=.433)&(u<=.679)
    low=h<.180+.031*np.sin(2*pi*f)
    m=(f-.33)*.41+.274
    ribbon=(h>m)&(h<m+.052)&(f>.19)&(f<.92)
    brick=(h>m-.062)&(h<m-.053)&(f>.24)&(f<.89)
    face=np.zeros((N,N,3),dtype=np.float32)+np.asarray((.147,.215,.171),dtype=np.float32)
    face[side]=(.142,.170,.133);face[panel&low]=(.257,.166,.107)
    face[panel&ribbon]=(.411,.319,.212);face[panel&brick]=(.399,.221,.137)
    face[(u>.903)&(v<.26)]=(.104,.121,.092)
    face=np.clip(face+weave[:,:,None]*np.asarray((1.08,.96,.79)),0.,1.).astype(np.float32)
    maps=(image_from_values("H292 atlased original dyed yarn and facing",face,out/"dyed-weave.png","sRGB"),
          image_from_values("H292 coherent yarn roughness",np.clip(.773+2.9*weave,.51,.93).astype(np.float32),out/"yarn-roughness.png","Non-Color"))
    Q=(("fabric","Textured juniper, biscuit, and warm saddle garment weave",(.147,.215,.171),.793,0.),
       ("hem","Deep forest folded hem",(.091,.114,.084),.805,0.),
       ("binder","Warm saddle edge binding",(.254,.168,.102),.723,0.),
       ("tab","Smoky walnut woven underside strap",(.139,.099,.068),.826,0.),
       ("closure","Black tea hook return and lower pad",(.090,.060,.043),.809,0.),
       ("mark","Quiet burnt ochre cloth maker tab",(.358,.204,.109),.781,0.),
       ("thread","Oat return stitch",(.403,.299,.173),.731,0.))
    O.clear()
    for k,name,c,r,m in Q:
        a=bpy.data.materials.new(name=name);a.use_nodes=True;a.diffuse_color=(*c,1.)
        t=a.node_tree.nodes["Principled BSDF"];t.inputs["Base Color"].default_value=(*c,1.)
        t.inputs["Roughness"].default_value=r;t.inputs["Metallic"].default_value=m
        t.inputs["Specular IOR Level"].default_value=.185
        if k=="fabric":
            for i,slot in enumerate(("Base Color","Roughness")):
                w=a.node_tree.nodes.new("ShaderNodeTexImage");w.image=maps[i];w.interpolation="Linear"
                a.node_tree.links.new(w.outputs["Color"],t.inputs[slot])
        O[k]=a

def hit(T,p,d,L):
    return T.ray_cast(p,d,L)[3]

def assess(T,V,over):
    S=T[BODY];open_count=0;solid_count=0;base_count=0;rim_count=0;clear=0;skin=[]
    # All four useful holes are through the first fabric layer; neighbouring
    # positive controls hit it. Side and top have separate orientations.
    for a,x,X,y,Y,_ in PORTS:
        u,v=axes(a);D=-np.eye(3)[a]
        for h in np.linspace(x+.008,X-.008,13):
            for k in np.linspace(y+.008,Y-.008,9):
                q=[0.,0.,0.];q[a]=H[a]+.035;q[u]=h;q[v]=k
                if a==2:q[2]+=DZ
                else:q[v]+=DZ
                if hit(S,q,D,.062) is not None:raise ValueError(("closed needed handle or rail slot",a,h,k))
                open_count+=1
        for h in np.linspace(x+.010,X-.010,11):
            for k in (y-.006,Y+.006):
                q=[0.,0.,0.];q[a]=H[a]+.035;q[u]=h;q[v]=k
                if a==2:q[2]+=DZ
                else:q[v]+=DZ
                k0=hit(S,q,D,.059)
                if k0 is None:raise ValueError(("positive swatch disappeared",a,h,k))
                solid_count+=1
    for x in np.linspace(-.154,.154,23):
        for z in np.linspace(.087,.519,25):
            for sy in (-1.,1.):
                if z>=.491:continue
                d=(0.,-sy,0.)
                q=(x,.164*sy,z)
                k=hit(S,q,d,.052)
                if k is None:raise ValueError(("front/back are not enclosing textile",x,z))
                r=np.asarray(q)+np.asarray(d)*(k+.000085)
                k1=hit(S,r,d,.004)
                if k1 is None or not .00118<k1+.000085<.0019:
                    raise ValueError(("actual textile thickness",q,k1))
                skin.append(k1+.000085)
    for x in np.linspace(-.161,.158,25):
        for y in np.linspace(-.093,.093,13):
            q=(x,y,.011)
            if hit(S,q,(0,0,1),.089) is not None:
                raise ValueError(("sleeve unexpectedly screens roller end",x,y))
            base_count+=1
    for x in (-WHEEL_X,WHEEL_X):
        for y in (-WHEEL_Y,WHEEL_Y):
            for a in np.linspace(0,2*pi,30,endpoint=False):
                q=(x+.014*cos(a),y+.020*sin(a),.010)
                if any(hit(T[j],q,(0,0,1),.098) is not None for j in (BODY,*RIMS,LAP,TAIL,PATCH)):
                    raise ValueError(("one of the four empty wheel quadrants is blocked",x,y,a))
                clear+=1
    for r in RIMS:
        if not over(r,BODY):raise ValueError(("detached seam binding",r))
        rim_count+=1
    for a,b in ((LAP,BODY),(TAIL,BODY),(LAP,PATCH),(TAIL,PATCH),(LABEL,BODY)):
        if not over(a,b):raise ValueError(("closed seam or overlap has no actual contact",a,b))
    for k in (-1,1):
        for n in (f"11 Tailored panel piping side {k+2}",f"12 Separate warm chain stitches side {k+2}"):
            if not over(n,BODY):raise ValueError(("decorative reinforcement floated",n))
    return {"open_handle_or_trolley_probe_rays":open_count,"border_swatch_witnesses":solid_count,
            "front_back_original_two_wall_probes":len(skin),"open_unsealed_underbody_probes":base_count,
            "dry_clear_wheel_quadrants_probes":clear,"bound_geometric_edges":rim_count,
            "cloth_sheet_observed_mm":[round(float(min(skin))*1000,6),round(float(max(skin))*1000,6)]}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H292 atlased exterior and closed sleeve seams UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected isolated fabric dust cover, not a suitcase: {sorted(set(target)^set(OB))}")
    count=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid tailored protective panel {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        count+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (405.<dm[0]<422. and 263.<dm[1]<282. and 520.<dm[2]<550.):
        raise ValueError(f"outside sleeve envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=2 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("sleeve/isolated woven coordinates incomplete")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("all cloth materials are passive")
    return {"format":fmt,"isolated_mesh_groups":len(OB),"welded_vertices":count,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Standalone removable fabric sleeve only; no case, compatibility, rolling safety, or dust rating."}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original removable dust textile with separate figured edges, true paired trolley apertures and wheel-mouth sleeve. Product only; no shell, wheels, dust rating or compatibility claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def toy():
    for key,C,r in (("toybody",(.200,.173,.147),.706),("toyrail",(.298,.247,.183),.462),("toytire",(.050,.055,.045),.737)):
        a=bpy.data.materials.new(name="Photography only "+key);a.use_nodes=True;a.diffuse_color=(*C,1.)
        p=a.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(*C,1.)
        p.inputs["Roughness"].default_value=r;O[key]=a
    model("Photo-only featureless case volume; not a deliverable",
          block(0.,0.,((.068,.154,.087,.049),(.089,.176,.103,.040),(.111,.188,.114,.041),(.512,.188,.114,.047),
                      (.543,.179,.105,.045),(.563,.155,.089,.042),(.567,.140,.084,.040)),22),"toybody",None)
    for x in (-WHEEL_X,WHEEL_X):
        for y in (-WHEEL_Y,WHEEL_Y):
            P=((-0.014,.020),(-.012,.026),(-.008,.0295),(.008,.0295),(.012,.026),(.014,.020))
            model(f"Photo-only simple wheel guide {x} {y}",stack(P,lambda p,j:(x+p[0],y+p[1]*cos(j*pi/32),.032+p[1]*sin(j*pi/32)),64,False),"toytire",None)
            p=np.array(((x,y,.026),(x,y,.095)))
            model(f"Photo-only wheel hub seating post {x} {y}",pipe(p,(0,1,0),.009,.009,False,24),"toyrail",None)
    for x in (-.0845,.0845):
        q=np.array(((x,.079,.535),(x,.079,.656),(x,.079,.721)))
        model(f"Photo-only uprights visible through separate opening {x}",pipe(q,(0,1,0),.0058,.0058,False,28),"toyrail",None)
    P=np.asarray([(.0845*cos(i),.079,.719+.020*sin(i)) for i in np.linspace(pi,0,38)])
    model("Photo-only retracted spring colour upper joining crosspiece",pipe(P,(0,1,0),.0079,.0097,False,28),"toytire",None)
    P=np.asarray([(.057*cos(t),-.008,.550+.052*sin(t)) for t in np.linspace(pi,0,43)])
    model("Photo-only top handle crossing cloth aperture",pipe(P,(0,1,0),.0092,.009,False,28),"toyrail",None)
    P=np.asarray([(.177+.054*sin(t),-.008,.445+.055*cos(t)) for t in np.linspace(pi,0,41)])
    model("Photo-only side handle crossing cloth aperture",pipe(P,(0,1,0),.0092,.009,False,28),"toyrail",None)

def stage(OB,view):
    if view=="fit":toy()
    if view=="heel":
        K=Matrix.Translation((0.,0.,.36))@Matrix.Rotation(1.38,4,'X')@Matrix.Translation((0.,0.,-.31))
        for o in OB.values():o.matrix_world=K@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.031 if view not in ("fit","heel") else (.0005 if view=="fit" else .143)
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.111,.086,.073,1.);p.inputs["Roughness"].default_value=.941
    p.inputs["Specular IOR Level"].default_value=.151
    V={"hero":((.720,-1.110,.764),(.001,-.008,.316),.713,1.085,-2.06,.46),
       "ports":((.518,-.115,.945),(.018,.014,.510),.579,.823,-2.03,.35),
       "fit":((.732,-.987,.793),(.003,.007,.366),.835,1.112,-2.03,.53),
       "heel":((.378,.653,.773),(.000,.024,.355),.795,.880,-2.00,.36)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"];k.inputs["Strength"].default_value=.14
    k.inputs["Color"].default_value=(.255,.210,.167,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.19,-.72,.88);l.data.energy=531*side;l.data.size=.84*s0;l.data.size_y=.62*s0;l.data.color=(1.,.918,.841)
        elif l.location.y>0:
            o=(.85,.93,.75);l.data.energy=424*side;l.data.size=.74*s0;l.data.size_y=.53*s0;l.data.color=(.890,.947,1.)
        else:
            o=(.96,-.58,.58);l.data.energy=172*side;l.data.size=.55*s0;l.data.size_y=.49*s0;l.data.color=(1.,.942,.873)
        if view=="ports":o=(o[0],o[1]*1.18,o[2]*.71)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","ports","fit","heel"),default="hero")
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
