"""H349 independent folding bath mesh sling, an original unoccupied digital prop.

Frida Grow-With-Me sling and Stokke Flexi Bath Newborn Support photographs
establish the edge-hung type, not dimensions or safety. No child, water,
retention, load rating, product compatibility, assembly or use instructions.
Only open and compact endpoint previews are provided; the morph is not a
cloth simulation. The study basin is temporary and never exported.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H349"
NX,NY=35,58
ZP=.1192
ZW=.142
A0=.14365
W=.14365
Y=.2245
END=105.
M={}

def P(t):
    u=max(0.,min(1.,float(t)));return u*u*(3.-2.*u)

def orient2(u,v):
    m=max(abs(u),abs(v));l=(abs(u)**5.6+abs(v)**5.6)**(1/5.6)
    f=1. if m==0 else 1.-(1.-m/max(1.e-10,l))*P((m-.75)/.25)
    return u*f,v*f

def fabric(u,v,d=0.):
    x,y=orient2(u,v)
    z0=ZP+.0144*max(0.,-v)**1.2-.0113*max(0.,v)**.9
    sag=(.074-.009*cos(pi*(v+.17)))*(1.-abs(u)**2.45)*(max(0.,1.-v*v)**.69)
    z=z0-sag+.0027*sin(8.2*u+5.3*v)*(1.-abs(u)**3)*(1.-abs(v)**3)
    return (x*W*(1.-.034*abs(y)**3+.017*abs(y)*max(0.,-y)),y*Y,z+d)

def idx_ring(n,closed=True):
    return [(i,(i+1)%n) for i in range(n if closed else n-1)]

def material_uv(u,v):
    return (u+1.)*.5,(v+1.)*.5

def holes():
    return [(i,j) for i in range(1,NX-1) for j in range(1,NY-1)
        if j not in (3,4,NY-5,NY-4) and (i not in (1,NX-2) or j not in (1,2,NY-3,NY-2))]

def net():
    R=set(holes());V=[];F=[];UV=[];slots=[];vi={};raw=[]
    dp=.00086
    tt=[(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0)]
    def point(u,v,t,l):
        p=(round(u,11),round(v,11),t,l)
        if p not in vi:
            d=t*(dp if l==0 else dp*.67)
            vi[p]=len(V);V.append(fabric(u,v,d));raw.append(material_uv(u,v))
        return vi[p]
    def face(a,k=0):
        F.append(tuple(a));UV.append(tuple(raw[i] for i in a));slots.append(k)
    for i in range(NX):
        for j in range(NY):
            a=2.*(i+.5)/NX-1.;b=2.*(j+.5)/NY-1.
            G=[(a+q/NX,b+w/NY) for q,w in tt]
            mats=1 if i in (0,NX-1) or j in (0,1,NY-2,NY-1) else 0
            L=[]
            for t in (1,-1):
                A=[point(u,v,t,0) for u,v in G]
                if (i,j) in R:
                    rt=.56+.048*sin(i*.50+j*.27)
                    B=[point(a+rt*cos(q*pi/4.-.75*pi)/NX,b+(.50+.026*cos(i*.39-j*.43))*sin(q*pi/4.-.75*pi)/NY,t,1) for q in range(8)]
                    for p,k in idx_ring(8):face((A[p],A[k],B[k],B[p]),mats)
                    L.append(B)
                else:
                    c=point(a,b,t,0)
                    for p,k in idx_ring(8):face((A[p],A[k],c),mats)
            if (i,j) in R:
                for p,k in idx_ring(8):face((L[0][p],L[0][k],L[1][k],L[1][p]),0)
            for q,k,s in ((0,2,j==0),(2,4,i==NX-1),(4,6,j==NY-1),(6,8,i==0)):
                if s:
                    for h in range(q,k):
                        u,v=G[h];x,y=G[(h+1)%8]
                        face((point(u,v,1,0),point(x,y,1,0),point(x,y,-1,0),point(u,v,-1,0)),1)
    return V,F,UV,slots

def tube(path,rad,n=40,roundz=1.0):
    V=[];F=[];UV=[]
    t=np.asarray(path);n0=len(t)
    for j,o in enumerate(t):
        u=t[min(j+1,n0-1)]-t[max(j-1,0)]
        u/=np.linalg.norm(u)
        w=np.cross(u,(0.,0.,1.))
        if np.linalg.norm(w)<.14:w=np.cross(u,(0.,1.,0.))
        w/=np.linalg.norm(w);k=np.cross(u,w)
        z=rad[j] if isinstance(rad,list) else rad
        for i in range(n):
            a=2*pi*i/n
            V.append(tuple(o+z*(w*cos(a)+roundz*k*sin(a))))
    for j,q in idx_ring(n0,False):
        for i,k in idx_ring(n):
            F.append((j*n+i,j*n+k,q*n+k,q*n+i))
            UV.append(((j/(n0-1),i/n),(j/(n0-1),(i+1)/n),(q/(n0-1),(i+1)/n),(q/(n0-1),i/n)))
    for j in (0,n0-1):
        q=len(V);V.append(tuple(t[j]))
        for i,k in idx_ring(n):
            F.append((j*n+i,j*n+k,q))
            UV.append(((.5+.49*cos(2*pi*i/n),.5+.49*sin(2*pi*i/n)),(.5+.49*cos(2*pi*k/n),.5+.49*sin(2*pi*k/n)),(.5,.5)))
    return V,F,UV,[0]*len(F)

def path(s,edge=False):
    a=.070 if not edge else .0715
    List=[(-1,s*t) for t in np.linspace(a,1.,90)]
    List += [(u,s) for u in np.linspace(-1,1,111)[1:]]
    List += [(1,s*t) for t in np.linspace(1.,a,90)[1:]]
    out=[fabric(u,v,0. if edge else -.0007) for u,v in List]
    return out

def rail(s):
    return tube(path(s),.0066,52,1.03)

def welting(s):
    return tube([(u*.982,v*.986,z+.00512) for u,v,z in path(s,True)],.00364,32,.84)

def hinge(side,half):
    lo,hi=(.1259,.1380) if half<0 else (.1401,.1562)
    P0=((lo,.00564),(hi,.00564),(hi+.00015,.0074),(hi,.01173),(hi-.0011,.01288),
        (hi-.0047,.01328),(lo+.0023,.01335),(lo+.0012,.01247),(lo,.01015))
    v=[];f=[];uv=[];n=112
    for x,r in P0:
        for j in range(n):
            a=j*2*pi/n;p=cos(a)
            y=cos(a)*r+.0100*P((r-.0072)/.0055)*(max(0.,p*half)**3)*half
            z=ZP+r*sin(a);v.append((x*side,y,z))
    for i,k in idx_ring(len(P0)):
        for a,b in idx_ring(n):
            f.append((i*n+a,i*n+b,k*n+b,k*n+a))
            uv.append(((i/len(P0),a/n),(i/len(P0),(a+1)/n),((i+1)/len(P0),(a+1)/n),((i+1)/len(P0),a/n)))
    return v,f,uv,[0]*len(f)

def pin(s):
    a=np.linspace(.1215,.1602,22)
    r=[.0069,.00735,.0050]+[.00483]*16+[.005,.00730,.00690]
    return tube([(float(s*p),0.,ZP) for p in a],r,76)

def pole_path(s,y):
    # Fabric frame and temporary bath rim lie on opposite sides of this
    # J-arch. A supporting liner under the arch remains separately editable.
    B=[((.1413,.120),(.145,.124),(.148,.141),(.156,.1505)),
       ((.156,.1505),(.164,.1634),(.182,.1618),(.193,.15965)),
       ((.193,.15965),(.2045,.1574),(.2088,.1504),(.2095,.1378)),
       ((.2095,.1378),(.2104,.1239),(.2110,.1131),(.2121,.1040))]
    back=y<0.
    shift=.003 if back else -.004
    pts=[]
    for q in B:
        a=np.asarray(q,dtype=float)
        for t in np.linspace(0.,1.,26)[0 if not pts else 1:]:
            u=1.-t;q0=u**3*a[0]+3*u*u*t*a[1]+3*u*t*t*a[2]+t**3*a[3]
            pts.append((s*q0[0],y,q0[1]+shift))
    return pts

def hook(s,y):
    q=pole_path(s,y)
    # The y span is wider than the rolled radial wall of the hook; oval
    # sectional molding keeps the separate rubber tongue visually distinct.
    V,F,UV,m=tube(q,.00760,52,1.105)
    V=[(x,y+(v-y)*1.82,z) for x,v,z in V]
    return V,F,UV,m

def pad(s,y):
    dz=.003 if y<0. else -.004
    a=np.linspace(0.,1.,51)
    # Keep the same dry display rim datum even when the two frame bow
    # heights differ: geometry only, no compression or retention claim.
    build=[]
    for u in a:
        x=.164+u*.031
        b=.14261+.00045*cos(2*pi*u)
        z=.1607+dz+.00084*sin(pi*u)
        t=.31+.69*P(u/.161)*P((1.-u)/.161)
        c=(b+z)*.5;rr=(z-b)*.5*t
        build.append((s*x,y,c,rr,t))
    V,F,UV,K=tube([c[:3] for c in build],.0031,48,1.)
    for j,(x,v,z,r,t) in enumerate(build):
        for i in range(48):
            u=2*pi*i/48.
            V[j*48+i]=(x,v+.0094*(.37+.63*t)*cos(u),z+r*sin(u))
    return V,F,UV,K

def tail_tag():
    L=[(.145,.131,.115),(.143,.133,.107),(.139,.139,.096),(.133,.148,.091),(.128,.160,.093)]
    P0=[]
    for i,j in idx_ring(len(L),False):
        if not P0:P0.append(L[i])
        for t in np.linspace(.125,1.,8):
            P0.append(tuple(np.array(L[i])*(1.-t)+np.array(L[j])*t))
    return tube(P0,.00426,48,.62)

def temp_basin():
    # Digital context only: an independent dry recipient with no water,
    # latch or operating instructions. Nominal sides align to demonstration.
    n=208
    profile=((.110,.206,.011),(.159,.266,.011),(.180,.277,.017),(.192,.287,.028),(.196,.289,.047),
       (.198,.291,.072),(.198,.292,.110),(.198,.293,.136),(.1968,.292,.1405),(.1955,.291,.14135),
       (.1765,.277,.14135),(.174,.270,.1409),(.1725,.269,.1396),(.1705,.266,.1361),(.1682,.261,.121),
       (.1605,.250,.088),(.141,.233,.049),(.129,.212,.029),(.110,.185,.0247),(.033,.122,.0247))
    a=np.linspace(0,2*pi,n,endpoint=False)
    V=[];F=[];UV=[]
    for x,y,z in profile:
        V.append([(x*np.sign(cos(w))*abs(cos(w))**.365,y*np.sign(sin(w))*abs(sin(w))**.365,z) for w in a])
    K=[q for a in V for q in a]
    for i,j in idx_ring(len(V),False):
        for k,q in idx_ring(n):
            F.append((i*n+k,i*n+q,j*n+q,j*n+k))
            UV.append(((k/n,i/len(V)),((k+1)/n,i/len(V)),((k+1)/n,j/len(V)),(k/n,j/len(V))))
    for i in (0,len(V)-1):
        u=len(K);K.append((0.,0.,profile[i][2]))
        for k,q in idx_ring(n):
            F.append((i*n+k,i*n+q,u));UV.append(((.5+.46*cos(2*pi*k/n),.5+.46*sin(2*pi*k/n)),
                                (.5+.46*cos(2*pi*q/n),.5+.46*sin(2*pi*q/n)),(.5,.5)))
    return K,F,UV,[0]*len(F)

def parts():
    g=[(ID+" porous continuous open hammock textile",net(),("mesh","dye")),
       (ID+" head continuous frame bow",rail(-1.),("body",)),
       (ID+" foot continuous frame bow",rail(1.),("body",)),
       (ID+" head seam welt",welting(-1.),("welt",)),
       (ID+" foot seam welt",welting(1.),("welt",)),
       (ID+" foot burnt sienna hanging tug",tail_tag(),("tag",))]
    for name,s in (("left",-1.),("right",1.)):
        g.append((ID+f" {name} hinge axle head",pin(s),("metal",)))
        for end,t,y in (("head",-1.,-.143),("foot",1.,.147)):
            g.extend(((ID+f" {end} {name} hinge interleaved barrel",hinge(s,t),("metal",)),
                      (ID+f" {end} {name} shaped rim arch",hook(s,y),("body",)),
                      (ID+f" {end} {name} soft rim liner",pad(s,y),("tag",))))
    return g

def kind(n):
    return "soft" if "hammock textile" in n else "rigid" if " foot " in n else "fixed"

def posed(x,angle,ty):
    if ty=="fixed":return tuple(x)
    a,b,c=x
    if ty=="soft":angle*=P((b+.028)/.084)
    if not angle:return tuple(x)
    A=pi*angle/180.;z=c-ZP
    return a,b*cos(A)-z*sin(A),ZP+b*sin(A)+z*cos(A)

def shade(k,n,c,r,m):
    G=bpy.data.materials.new(ID+" "+n);G.use_nodes=True;G.diffuse_color=(*c,1.)
    p=G.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=G.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.30
    p.inputs["Sheen Weight"].default_value=.19 if k in ("mesh","dye","welt") else 0.
    M[k]=G;return G

def materials(out):
    shade("mesh","low warm lichen net",(.195,.249,.184),.748,.0)
    shade("dye","charcoal woven edge binding",(.132,.171,.129),.755,.0)
    shade("body","bone ceramic matte modeled frame",(.414,.315,.215),.584,.01)
    shade("welt","roasted oat border cord",(.332,.226,.147),.738,.0)
    shade("tag","paprika soft contact pads",(.331,.119,.069),.707,.0)
    shade("metal","dim pottery bronze pivot caps",(.278,.193,.112),.461,.37)
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];v=u.T
    a=.706+.081*np.sin(2*pi*(527*u+273*v))*np.sin(2*pi*(269*u-383*v))+.023*np.cos(2*pi*(187*u+539*v))
    b=.586+.044*np.sin(2*pi*(2.1*u+444*v))+.018*np.cos(2*pi*(221*u+391*v))
    A=image_from_values(ID+" field hemp-like net micro roughness",a,T/"woven-pore-surface.png","Non-Color")
    B=image_from_values(ID+" soft molded frame micro roughness",b,T/"ceramic-frame-surface.png","Non-Color")
    for k,m in M.items():
        p=m.node_tree;i=p.nodes.new("ShaderNodeTexImage");i.image=A if k in ("mesh","dye","welt","tag") else B
        p.links.new(i.outputs["Color"],p.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,keys):
    v,f,UV,K=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Woven field and independent frame grain")
    for k in keys:d.materials.append(M[k])
    for j,q in enumerate(d.polygons):
        q.material_index=K[j];q.use_smooth=len(q.vertices)==4
        for i,c in zip(q.loop_indices,UV[j]):L.data[i].uv=c
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o)
    ty=kind(n)
    if ty!="fixed" and not n.startswith("Staging"):
        o.shape_key_add(name="Hanging mesh open",from_mix=False)
        sh=o.shape_key_add(name="Compact storage endpoint",from_mix=False)
        sh.value=0.;sh.slider_max=1.
        for j,v2 in enumerate(d.vertices):sh.data[j].co=posed(tuple(v2.co),END,ty)
        o["storage_scope"]="Shape preview endpoints, not continuous physics simulation."
    return o

def tree(o,angle=0.):
    ty=kind(o.name);W=o.matrix_world
    return BVHTree.FromPolygons([W@Vector(posed(tuple(q.co),angle,ty)) for q in o.data.vertices],
                                 [tuple(p.vertices) for p in o.data.polygons])

def raw(g):
    v,f,_,_0=g;return BVHTree.FromPolygons(v,f)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update();sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=20:raise ValueError(f"unexpected component count; no staging basin is part of output {len(O)}")
    vv=0;motions=0;err=0.
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError("invalid manifold weave, frame or barrel "+n)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        d=2-2*len(holes()) if "hammock textile" in n else 0 if "barrel" in n else 2
        if chi!=d or not o.data.uv_layers.active:raise ValueError(f"actual open hole, seam or morph-compatible UV geometry missing {n,chi,d}")
        vv+=len(b.verts);b.free()
        ty=kind(n)
        if ty!="fixed":
            if not o.data.shape_keys or len(o.data.shape_keys.key_blocks)!=2:raise ValueError("real storage endpoint absent: "+n)
            m=o.data.shape_keys.key_blocks[1]
            if m.value!=0.:raise ValueError("primary local artifact must be saved in the open pose")
            q=np.array([posed(tuple(v.co),END,ty) for v in o.data.vertices])
            s=np.array([tuple(v.co) for v in m.data])
            e=float(np.linalg.norm(q-s,axis=1).max())
            if e>.000095:raise ValueError(f"portable fold endpoint position drift {n,e}")
            err=max(err,e);motions+=1
    if motions!=10:raise ValueError(f"morph missing on one or more associated parts {motions}")
    base=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    fold=np.array([tuple(o.matrix_world@Vector(posed(tuple(v.co),END,kind(n)))) for n,o in O.items() for v in o.data.vertices])
    dm=np.ptp(base,axis=0)*1e3;df=np.ptp(fold,axis=0)*1e3
    if not (435.<dm[0]<455. and 448.<dm[1]<470. and 98.<dm[2]<143. and df[1]<dm[1]*.72 and df[2]>dm[2]*1.65):
        raise ValueError(f"unexpected hammock and storage extents {dm,df}")
    Q=lambda t:next(o for n,o in O.items() if t in n)
    X={n:tree(o) for n,o in O.items()}
    B=lambda t:X[Q(t).name]
    S0=B("hammock textile")
    F0=B("head continuous");F1=B("foot continuous")
    for end,R in (("head",F0),("foot",F1)):
        if not S0.overlap(R) or not R.overlap(B(end+" seam")):raise ValueError("fabric border fails to follow its bow")
        for side in ("left","right"):
            H=B(end+" "+side+" hinge");A=B(end+" "+side+" shaped");L=B(end+" "+side+" soft")
            if not (R.overlap(H) and R.overlap(A) and A.overlap(L)):
                raise ValueError(f"bow missing intentional molded part connection {end,side,tuple(bool(x) for x in (R.overlap(H),R.overlap(A),A.overlap(L)))}")
    if not F1.overlap(B("hanging tug")):raise ValueError("soft storage lug is not attached to its frame")
    for side in ("left","right"):
        P0=B(side+" hinge axle");l=B("head "+side+" hinge");r=B("foot "+side+" hinge")
        if l.overlap(r) or l.overlap(P0) or r.overlap(P0):raise ValueError("hinge bore interference")
    fixed=[(n,X[n]) for n in O if (" head " in n and "axle" not in n)]
    for a in (0.,26.,52.,79.,END):
        for n,o in O.items():
            if kind(n)!="rigid":continue
            T=tree(o,a)
            blocked=[key for key,G in fixed if T.overlap(G)]
            if blocked:raise ValueError(f"rigid halves hit during articulated geometric preview {n,a,blocked}")
    n0=0;pores=set(holes())
    for i in range(1,NX-1,3):
        for j in range(1,NY-1,4):
            if (i,j) not in pores:continue
            u=(2*i+1)/NX-1.;v=(2*j+1)/NY-1.
            x,y,z=fabric(u,v)
            if S0.ray_cast((x,y,z+.009),(0.,0.,-1.),.018)[0] is not None:
                raise ValueError("a mesh pore is cosmetic rather than physically open")
            n0+=1
    fixture=raw(temp_basin())
    cross=[n for n,Z in X.items() if Z.overlap(fixture)]
    if cross:raise ValueError(f"the unoccupied stage bath study crosses the digital sling {cross}")
    h=[]
    for side,s in (("left",-1.),("right",1.)):
        for end,y in (("head",-.143),("foot",.147)):
            L=B(end+" "+side+" soft")
            for x in (.176,.181,.187,.193):
                for dy in (-.003,.0,.003):
                    a=(s*x,y+dy,.185)
                    q=fixture.ray_cast(a,(0.,0.,-1.),.083)[0]
                    p=L.ray_cast((a[0],a[1],.128),(0.,0.,1.),.045)[0]
                    if p is None or q is None or not .00067<p[2]-q[2]<.0108:
                        raise ValueError(f"expected virtual rim-overhang position missing {side,end,x,dy,p,q}")
                    h.append((p[2]-q[2])*1000)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            a,b,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("invalid portable GLB")
            d=json.loads(f.read(l))
        images=d.get("images",[])
        if len(images)!=2 or any("bufferView" not in n for n in images):raise ValueError("fiber and molded finish maps missing")
        if sum(1 for mesh in d.get("meshes",[]) if all("targets" in p for p in mesh["primitives"]))!=10:
            raise ValueError("portable morph storage endpoints missing")
    return dict(format=fmt,world_open_mm=dm.round(3).tolist(),world_storage_mm=df.round(3).tolist(),
        closed_components=len(O),welded_vertices=vv,physical_open_mesh_cells=len(holes()),actual_direct_open_pore_rays=n0,
        portable_morph_endpoints=motions,max_endpoint_vertex_error_mm=round(err*1000,5),clear_rigid_fold_states=5,
        real_four_hook_study_wall_beams=len(h),rim_to_digital_pad_gap_mm=[round(min(h),5),round(max(h),5)],
        closed_artifact_no_water_or_infant_support_certification=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Independent folding mesh sling digital article, no child, water, clinical, design safety, load, support or compatibility claim. Show open and storage only."
    O[0]["references"]="Frida Grow-With-Me and Stokke Flexi Bath Newborn Support official visuals establish independent edge-hung cloth type. No vendor mesh, dimensions, logos or pattern copied."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True,export_morph=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    f=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    p=f.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.104,.080,.065,1.);p.inputs["Roughness"].default_value=.927
    p.inputs["Specular IOR Level"].default_value=.23
    f.location.z=.015 if view!="basin" else 0.
    if view=="fold":
        for o in O.values():
            if kind(o.name)!="fixed":o.data.shape_keys.key_blocks[1].value=1.
        bpy.context.view_layer.update()
    elif view=="basin":
        shade("temp","render-only blush matte rehearsal basin",(.303,.204,.159),.57,.0)
        mesh("Staging only empty stand-in bath shell",temp_basin(),("temp",))
    V={"hero":((.586,-.600,.591),(0.,.0,.089),.625,.87),
       "fold":((.532,-.456,.446),(0.,-.064,.185),.585,.92),
       "basin":((-.602,-.486,.581),(0.,0.,.104),.762,.90),
       "mesh":((.189,-.292,.291),(.067,-.110,.098),.249,.88)}
    Pos,A,S0,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.53,"fold":-1.67,"basin":-1.59,"mesh":-1.74}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.174
    w.inputs["Color"].default_value=(.239,.207,.180,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.444,-.320,.523);o.data.energy=51.5 if view=="mesh" else 77.6
            o.data.size=.399;o.data.size_y=.192;o.data.color=(1.,.912,.806)
        elif o.location.y>0:
            o.location=(.466,.266,.422);o.data.energy=39.7 if view=="mesh" else 55.6
            o.data.size=.362;o.data.size_y=.101;o.data.color=(.880,.947,1.)
        else:
            o.location=(.345,-.371,.243);o.data.energy=15.2
            o.data.size=.275;o.data.size_y=.138
        orient(o,A)
    cam.location=Pos;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S0
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","fold","basin","mesh"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
