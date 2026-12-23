"""Aster Bend | H391 original dry soft-shaft household exhaust-duct brush.

Hand-held digital appearance only. The coarse circular lint head on sectional
curved stems is not a radiator fin duster or plumbing auger. No drill interface,
real motion, thermal performance, compatibility, operating or safety claims.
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

ID="H391"
REFS=("https://www.hy-c.com/gardus-product/linteater-dryer-vent-cleaning-kit ; "
      "https://www.deflecto.com/product/air-distribution/home-air-dryer-venting/dryer-vent-cleaning-kit-6-pack/")
Z=.0546
XC=.176
O={}
CORE="Independent dark radial brush spool with closed forward dome"
GRIP="Oval cherry manual grip with blind axial sleeve"
SLOT="Warm tea bronze female extension with actual annular bore"
JOINT="Rear modular extension inset capped pin"
FIB=("Cocoa tuft bundles reaching in all quadrants","Muted rye filament contrast","Occasional flax ends")
CNS=(2100,760,360)
FRONT=("Forward honest sweeping flexible extension",SLOT,"Female lip integral closed collar","Six rounded tactile outer ribs",
       "End soft transition molded olive neck","Dark double shoulder behind brush spool",CORE,"Rounded closed front silicone dome",
       "Muted copper rim around front carrier",*FIB)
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

def center(y):
    y=np.asarray(y)
    x=XC*E((y+.010)/.376)
    z=np.full_like(y,Z,dtype=np.float64)
    return np.stack((x,y,z),axis=-1)

def ring(P,x,y0=0.,N=100,closed=False):
    return stack(P,lambda p,i:(x+p[1]*cos(2*pi*i/N),y0+p[0],Z+p[2]*sin(2*pi*i/N)),N,closed)

def cyl(P,x,y0=0.,N=112,closed=False):
    return ring([(y,r,r) for y,r in P],x,y0,N,closed)

def grip():
    return ring(((-.570,.0088,.0091),(-.568,.0140,.0128),(-.563,.0184,.0146),(-.553,.0201,.0152),
                 (-.5405,.0199,.0151),(-.5139,.01935,.0147),(-.486,.01898,.0148),
                 (-.465,.01711,.0138),(-.444,.01205,.0114),(-.434,.01015,.0091),
                 (-.4311,.0082,.00748),(-.4304,.00542,.00494),(-.4323,.00475,.0041),
                 (-.443,.00459,.00382),(-.458,.00422,.00382),(-.461,.00381,.00334)),0.,N=124)

def grip_collar():
    return ring(((-.44365,.0096,.00825),(-.44285,.00933,.00812),(-.4315,.00569,.00495),
                 (-.4299,.0054,.00458),(-.4297,.00776,.0068),(-.433,.00971,.00787),
                 (-.441,.01047,.00919),(-.4436,.01017,.00883)),0.,N=100,closed=True)

def rod(lead):
    a,b=(-.052,.340) if lead else (-.453,-.05729)
    t=np.linspace(a,b,310 if lead else 207);u=(t-a)/(b-a)
    P=center(t)
    w=.00355+.00024*np.cos(2*pi*u)+(.00049 if lead else .00036)*E((u-.9)/.10)
    h=.00343+.00036*np.cos(2*pi*u)+(.00038 if lead else .00025)*E((u-.9)/.10)
    if lead:
        q=.00181*(1.-E((t+.049)/.020))
        w+=q;h+=q
    return tubular(t,P,w,h,58)

def receiver():
    P=((-.07804,.00519),(-.077,.00774),(-.0744,.01025),(-.066,.01114),
       (-.042,.01035),(-.027, .00721),(-.0246,.00592),(-.0263,.00501),
       (-.0392,.00428),(-.051,.00421),(-.0632,.00439),
       (-.0759,.00464),(-.07798,.00509))
    # Forward side is a small separate molded annular end around the extension.
    return cyl(P,0.,N=132,closed=True)

def nipple():
    return cyl(((-.094,.00304),(-.091,.00691),(-.083,.00821),(-.07991,.00728),
                 (-.07895,.00512),(-.0752,.00410),(-.0593,.00408),(-.05823,.00374),
                 (-.05774,.00312)),0.,N=100)

def lip():
    return cyl(((-.07372,.00507),(-.07310,.00470),(-.0718,.00462),(-.07098,.00489),(-.0709,.01038),
                 (-.07143,.01074),(-.07286,.01079),(-.0737,.01051)),0.,N=104,closed=True)

def ribs():
    VV=[];FF=[];UU=[]
    for j in range(6):
        a=2*pi*j/6;r=.01102
        L=np.linspace(-.0661,-.0452,26);q=np.array((cos(a),0.,sin(a)))
        W=(np.sin(np.linspace(0,pi,len(L)))**.76*.00087)+.00064
        P=np.stack((np.full(len(L),r*q[0]),L,np.full(len(L),Z+r*q[2])),axis=1)
        v,f,u=tubular(L,P,W,W*.91,26)
        k=len(VV);VV.extend(v);FF.extend(tuple(k+x for x in g) for g in f);UU.extend(u)
    return VV,FF,UU

def neck():
    y=np.linspace(.3194,.381,91);u=np.linspace(0,1,len(y))
    R=.00348+.0061*E(u);R*=1.+.016*np.sin(62*pi*u)
    return tubular(y,center(y),R,R*.983,68)

def shoulder():
    return cyl(((.362,.0062),(.364,.0095),(.369,.0123),(.372,.0134),(.386,.0174),
                 (.391,.0185),(.3952,.0147)),XC,N=104)

def brushcore():
    return cyl(((.371,.0094),(.3734,.0133),(.379,.01615),(.3895,.0173),
                 (.401,.01675),(.423,.0158),(.436,.0164),(.446,.01326),
                 (.450,.00943),(.4512,.00493)),XC,N=144)

def topring():
    return cyl(((.433,.0148),(.43339,.0146),(.4342,.01446),(.43561,.01467),
                 (.4358,.01648),(.4353,.01695),(.434,.01694),(.433,.01653)),XC,N=111,closed=True)

def button():
    return cyl(((.4453,.0103),(.4475,.01069),(.45112,.00789),(.45365,.00447),(.4552,.00264)),XC,N=103)

def tuft(j):
    rng=np.random.default_rng(391025+j)
    V=[];F=[];U=[]
    for i in range(CNS[j]):
        u=(i+.5)/(CNS[j])
        a=2*pi*((i*.61803398875 + .017*rng.uniform(-1.,1.)) % 1.)
        y=.3794+u*.053
        k=.01511+.0007*cos(3*pi*u)+rng.uniform(-.00051,.00051)
        r=.0442+.00498*sin(pi*u)**.81+rng.uniform(-.00288,.00218)
        t=np.linspace(0.,1.,8)
        theta=a+.148*t+.029*np.sin(6*pi*t+i*.24)
        rs=k+(r-k)*(t*.92+.08*t*t)
        yy=y+(rng.uniform(.0061,.0112)+.00895*sin(3*a))*t-.00113*np.sin(2*pi*t)
        P=np.stack((XC+rs*np.cos(theta),yy,Z+rs*np.sin(theta)),axis=-1)
        w=(.000202+.000088*rng.random())*(1.-.64*t*t)
        v,f,m=tubular(t,P,w,w*.83,6)
        k=len(V);V.extend(v);F.extend(tuple(i+k for i in e) for e in f);U.extend(m)
    return V,F,U

@lru_cache(maxsize=1)
def specs():
    Q=[(GRIP,grip(),"cherry",2),("Oiled chestnut grip ferrule",grip_collar(),"cherry",0),
       ("Rear separate dark gold straight extension",rod(False),"rear",2),
       (JOINT,nipple(),"brass",2),
       (FRONT[0],rod(True),"olive",2),(SLOT,receiver(),"brass",0),
       (FRONT[2],lip(),"bronze",0),(FRONT[3],ribs(),"bronze",12),
       (FRONT[4],neck(),"rear",2),(FRONT[5],shoulder(),"olive",2),(CORE,brushcore(),"head",2),
       (FRONT[7],button(),"rear",2),(FRONT[8],topring(),"bronze",0)]
    for j,c in enumerate(("hair","oat","thread")):Q.append((FIB[j],tuft(j),c,2*CNS[j]))
    return tuple(Q)

def materials(out):
    N=768;Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(391)
    z=rng.normal(size=X.shape)
    wood=.022*np.sin(2*pi*(X*42+.38*np.cos(Y*4.5)+.10*np.sin(Y*33)))+.013*np.cos(2*pi*(X*109+.27*np.sin(Y*12)))+.0055*z
    coat=.0056*z+.0036*np.cos(2*pi*(X*132+Y*178))
    head=.0071*z+.0085*np.sin(2*pi*188*X)*np.cos(2*pi*(Y*131+.24*np.sin(X*6)))
    Q=(("cherry","Satin toasted cherry longitudinal grain",(.451,.218,.093),.54,.05,wood),
       ("brass","Muted honey soft metallic coupling",(.384,.253,.147),.469,.62,None),
       ("bronze","Milled browned copper collar rings",(.305,.169,.094),.498,.61,None),
       ("olive","Muted sage warm grey flexible front stem",(.195,.222,.144),.651,.05,coat),
       ("rear","Soft chocolate brown rear elastic sleeve",(.142,.102,.066),.709,.04,None),
       ("head","Deep cocoa woven round filament holder",(.157,.107,.071),.684,.07,head),
       ("hair","Soft umber radial strand mass",(.263,.178,.119),.878,0.,None),
       ("oat","Warm rye fiber glint",(.423,.307,.204),.861,0.,None),
       ("thread","Low contrast occasional oat split ends",(.487,.353,.239),.894,0.,None))
    O.clear()
    for k,name,c,r,m,t in Q:
        a=bpy.data.materials.new(name=name);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
        q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.20
        if t is not None:
            c=np.clip(np.asarray(c)[None,None,:]+t[:,:,None]*np.asarray((1.,.79,.58)),0.,1.).astype(np.float32)
            b=image_from_values("H391 "+k,c,out/(k+".png"),"sRGB")
            n=a.node_tree.nodes.new("ShaderNodeTexImage");n.image=b;n.interpolation="Linear"
            a.node_tree.links.new(n.outputs["Color"],q.inputs["Base Color"])
        O[k]=a

def assess(T,V,over):
    cap=T[GRIP];slot=T[SLOT];stem=T[JOINT];head=T[CORE];far=T[FRONT[0]]
    holes=0;space=[];fins=[];layers=[];topo=0
    for x in np.linspace(-.00187,.00187,19):
        for z in np.linspace(-.00157,.00157,15)+Z:
            r=cap.ray_cast((x,-.417,z),(0,-1,0),.058)[0]
            if r is None or not -.46106<r[1]<-.46094:raise ValueError(("real hand grip blind base",x,z,r))
            holes+=1
    for y in (-.0738,-.07011,-.06631,-.0611):
        for t in np.linspace(0.,2*pi,101,endpoint=False):
            d=(cos(t),0.,sin(t))
            a=slot.ray_cast((0.,y,Z),d,.014)[3]
            b=stem.ray_cast((0.,y,Z),d,.014)[3]
            if a is None or b is None or not .00024<a-b<.00072:
                raise ValueError(("one real shaft pin and separately hollow extension cup",y,t,a,b))
            space.append((a-b)*1000.)
    for y in np.linspace(.020,.309,63):
        x,_,z=center(y)
        p=far.ray_cast((x,y,z),(0,0,1),.015)[0]
        q=far.ray_cast((x,y,z),(0,0,-1),.015)[0]
        if p is None or q is None or not .0059<p[2]-q[2]<.0091:
            raise ValueError(("continuous bent stem physical section",x,y,z,p,q))
        layers.append(float(p[2]-q[2]))
    for n in FIB:
        v=V[n];rad=np.hypot(v[:,0]-XC,v[:,2]-Z);A=np.arctan2(v[:,2]-Z,v[:,0]-XC)
        cells=np.histogram(A[rad>.035],np.linspace(-pi,pi,25))[0]
        if min(cells)<65 or max(rad)>.0521 or max(rad)<.0491 or min(rad)>.015:
            raise ValueError(("true 360 degree bristle field",n,len(v),min(rad),max(rad),min(cells)))
        fins.extend(int(r) for r in cells)
    for t in np.linspace(0.,2*pi,63,endpoint=False):
        d=(cos(t),0.,sin(t))
        a=head.ray_cast((XC,.405,Z),d,.026)[3]
        if a is None or not .0162<a<.0174:raise ValueError(("distinct rounded head and distinct surviving tuft bed",t,a))
        topo+=1
    for a,b in ((GRIP,"Oiled chestnut grip ferrule"),(JOINT,"Rear separate dark gold straight extension"),
                (SLOT,FRONT[0]),(SLOT,FRONT[2]),(SLOT,FRONT[3]),(FRONT[4],FRONT[0]),(FRONT[4],FRONT[5]),
                (FRONT[5],CORE),(CORE,FRONT[7]),(CORE,FRONT[8]),(CORE,FIB[0]),(CORE,FIB[1]),(CORE,FIB[2])):
        if not over(a,b):raise ValueError(("part needs genuine seating in original assembled pose",a,b))
    if over(SLOT,JOINT):raise ValueError("closed clearance must not be simulated by merged surfaces")
    return {"carved_blind_wood_grip_rays":holes,"annular_bore_vs_end_pin_witnesses":len(space),
            "dry_bore_radial_clearance_preview_mm":[round(min(space),8),round(max(space),8)],
            "continuous_flexible_stem_sections":len(layers),"true_radial_working_head_cells":len(fins),
            "true_radial_head_seat_rays":topo,"number_of_real_closed_geometry_fiber_strands":sum(CNS)}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H391 axis checked shell and bristle UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected isolated flexible duct brush: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid duct-brush component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (241.<dm[0]<258. and 1009.<dm[1]<1045. and 94.<dm[2]<108.):
        raise ValueError(f"unexpected domestic duct brush envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated duct brush components or packed original maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Dry household vent brush digital prop only; not an appliance test, actual installation, compatibility or efficacy claim."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original dry domestic air duct brush with two modular curved extensions and a large real radial filament bed. No appliance or powered attachment."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view=="join":
        M=Matrix.Translation((.015,.052,.029))
        for n in FRONT:
            o=OB[n];o.matrix_world=M@o.matrix_world
    elif view=="round":
        m=bpy.data.materials.new("Photo only half-depth tin swatch")
        m.use_nodes=True;m.diffuse_color=(.290,.242,.199,1.)
        n=m.node_tree.nodes["Principled BSDF"];n.inputs["Base Color"].default_value=(.290,.242,.199,1.)
        n.inputs["Roughness"].default_value=.648;n.inputs["Metallic"].default_value=.60;O["sample"]=m
        Q=((.413,.0549),(.4143,.0539),(.491,.0539),(.4938,.0549),
           (.4939,.05825),(.492,.0591),(.4140,.0591),(.413,.0581))
        def f(a,i):
            u,r=Q[i]
            return (XC+r*cos(a),u,Z+r*sin(a))
        g=stack(tuple(np.linspace(pi*1.09,pi*1.91,106)),f,len(Q),False)
        model("Excluded photography-only open exhaust coupon",g,"sample",None)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.0045
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.936,-.330,.578),(.085,-.060,.065),1.129,.624,-2.17,.515),
       "brush":((.356,.491,.216),(.173,.411,.052),.173,.853,-2.22,.133),
       "join":((.174,-.190,.234),(.006,-.057,.067),.214,.875,-2.21,.146),
       "round":((.399,.502,.254),(.177,.417,.047),.217,.876,-2.24,.150)}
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
        if view=="brush":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","brush","join","round"),default="hero")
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
