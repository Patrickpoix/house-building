"""H339 contoured suction-cup bath headrest. Original oat spacer-fabric styling,
thin shoulder apron, dark soft sewn binding and two rows of real concave cups.
Primary visuals: Gorilla Grip Mesh Bath Pillow and Everlasting Comfort Bath Pillow.
H336 is a temporary show-fit reference only. No suction/grip, clinical, load,
safety, material permeability or all-tub compatibility assertions.
"""
from math import cos,pi,sin,sqrt
from pathlib import Path
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio
from h336_freestanding_soaking_bathtub import parts as bathtub_geometry

ID="H339"
N,MN=74,66
M={}
def sp(x,p):
    return np.sign(x)*abs(x)**p

def surf(u,v,sg):
    shape=(.60+.40*sqrt(max(.10,1.-.81*v*v)))*(.927-.070*v+.028*cos(pi*v))
    x=.1695*u*shape+.00175*sin(3.1*v)*(1-u*u)
    z=.014+.1395*v+.0121*v**7*(1-u*u)+.0032*sin(5.01*u+2*v)*(1-v*v)
    dorsal=.0063+.0103*u*u-.0078*v*v-.0034*v+.00100*sin(4.1*u+3.3*v)
    taper=((1.-abs(u)**4.1)*(1.-abs(v)**4.05))**.66
    upper=.0311*np.exp(-((v-.475)/.515)**2)
    bolster=.0312*np.exp(-((v-.026-.088*u*u)/.289)**2)
    crown_wing=.0405*np.exp(-((abs(u)-.565)/.278)**2-((v-.495)/.540)**2)
    cup=.0176*np.exp(-((u)/.347)**2-((v-.493)/.343)**2)
    lower=.0160*np.exp(-((v+.58)/.50)**2)
    rib=.00125*cos(7.8*u-3.3*v)*cos(9.*v+1.13)
    thick=.0115+taper*(.0148+upper+bolster+crown_wing+lower-cup)+rib
    return np.array((x,dorsal if sg>0 else dorsal-thick,z))

CUPUV=((-0.575,.452),(.575,.452),(-.574,-.383),(.574,-.383))
CENTRES=[tuple(surf(u,v,1)) for u,v in CUPUV]
RAD=.0267
def perim():
    I=[(-1.+2*j/N,-1.) for j in range(N)]
    I.extend((1.,-1.+2*j/MN) for j in range(MN))
    I.extend((1.-2*j/N,1.) for j in range(N))
    I.extend((-1.,1.-2*j/MN) for j in range(MN))
    return I

def seam_site(u,v,s=.5):
    a=surf(u,v,1);b=surf(u,v,-1)
    p=(1.-s)*b+s*a
    d=np.array((p[0],0.,p[2]-.014));d/=np.linalg.norm(d)
    return p+.0033*sin(pi*s)*d

def body():
    V=[];F=[];idx={}
    def point(q):
        s=tuple(round(float(x),10) for x in q)
        if s not in idx:idx[s]=len(V);V.append(tuple(q))
        return idx[s]
    for j in range(MN):
        for i in range(N):
            u0=-1.+2*i/N;u1=-1.+2*(i+1)/N
            v0=-1.+2*j/MN;v1=-1.+2*(j+1)/MN
            T=((u0,v0),(u1,v0),(u1,v1),(u0,v1))
            A=tuple(point(surf(u,v,1)) for u,v in T)
            B=tuple(point(surf(u,v,-1)) for u,v in T[::-1]);F.extend((A,B))
    R=perim();Q=[[point(seam_site(u,v,k)) for u,v in R] for k in (0.,.14,.28,.45,.58,.74,.88,1.)]
    for i in range(len(R)):
        j=(i+1)%len(R)
        for a,b in zip(Q,Q[1:]):F.append((a[i],a[j],b[j],b[i]))
    return V,F

def loft(R,closed=False):
    W=len(R[0]);L=len(R);v=[tuple(p) for r in R for p in r]
    f=[(i*W+j,i*W+(j+1)%W,((i+1)%L)*W+(j+1)%W,((i+1)%L)*W+j)
         for i in range(L if closed else L-1) for j in range(W)]
    if not closed:f.extend((tuple(reversed(range(W))),tuple(range((L-1)*W,L*W))))
    return v,f

def add(g,h):
    v,f=g;w,q=h;k=len(v);v.extend(w);f.extend(tuple(i+k for i in a) for a in q)
    return g

def tube(Q,r,closed=False,axis=(0.,1.,0.),n=9):
    P=np.asarray(Q);A=[]
    for j,p in enumerate(P):
        a=P[j-1] if j or closed else p
        b=P[(j+1)%len(P)] if closed else P[min(j+1,len(P)-1)]
        d=b-a;d/=np.linalg.norm(d)
        ax=np.array(axis)
        if abs(np.dot(ax,d))>.94:ax=np.array((1.,0.,0.))
        if abs(np.dot(ax,d))>.94:ax=np.array((0.,0.,1.))
        e=np.cross(d,ax);e/=np.linalg.norm(e);f=np.cross(d,e)
        rr=r if np.ndim(r)==0 else r[j]
        A.append([p+rr*(e*cos(t)+f*sin(t)) for k in range(n) for t in (2*pi*k/n,)])
    return loft(A,closed)

def welt():
    R=np.array([seam_site(u,v,.47) for u,v in perim()])
    return tube(R,.00289+.00024*np.sin(np.arange(len(R))*2*pi*7/len(R)),True,n=10)

def curve(Q,count=14):
    X=np.asarray(Q);P=[]
    for k in range(len(X)):
        a,b,c,d=(X[(k+i)%len(X)] for i in (-1,0,1,2))
        for t in np.arange(count)/count:
            P.append((2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)*.5)
    return np.asarray(P)

def stitches():
    g=([],[])
    for a in np.linspace(-.898,.894,69):
        W=[]
        for i in range(8):
            t=i/7;u=a+.026*t
            v=-.214+.052*cos(pi*u)-.037*cos(2*pi*u)-.018*sin(2.2*u)
            p=surf(u,v,-1)
            p[1]-=.00068+.00047*sin(pi*t)+.00012*cos(pi*u)
            W.append(p)
        add(g,tube(W,.00056,False,n=8))
    for u in (-.87,.87):
        for v in np.linspace(-.71,.71,25):
            W=[]
            for k in range(7):
                t=k/6;z=v+t*.027;P=surf(u-.016*cos(3*z),z,-1)
                P[1]-=.00063+.00032*sin(pi*t)
                W.append(P)
            add(g,tube(W,.00045,False,n=7))
    return g

def cup(i):
    x,b,z=CENTRES[i]
    a=1. if i<2 else .96
    P=((.0019,.00640),(.00565,.00658),(.00742,.0093),(.00875,.0149),(.01060,.01588),
       (.01231,.01406),(.01431,.01289),(.01958,.01283),(.02203,.01437),
       (.02582,.01960),(.02865,.02375),(.03071,.02673),(.03270,.02745),
       (.03384,.02718),(.03405,.02555),(.03336,.02376),(.03164,.02061),
       (.03026,.01817),(.02891,.01611),(.02774,.01344),(.02508,.00922),
       (.02368,.00682),(.02305,.00411),(.02310,.00142))
    return loft([[(x+a*r*cos(t),b+y+.00020*sin(5*t)*min(1.,r/.023),z+a*r*sin(t))
                  for j in range(128) for t in (j*2*pi/128,)] for y,r in P])

def anchors(i):
    x,b,z=CENTRES[i];p=.013+.00035*(i%2)
    return loft([[(x+r*cos(t),b+y,z+r*sin(t)) for j in range(76) for t in (j*2*pi/76,)]
                for y,r in ((-.00355,p-.001),(-.00226,p+.0011),(.00301,p+.0015),
                (.00417,.0124),(.00433,.00775),(.0025,.00605),(-.00138,.00575),(-.00333,.0094))],True)

def tab(i):
    x,b,z=CENTRES[i]
    theta=-.43*pi if i%2==0 else -.57*pi
    a=np.array((cos(theta),0.,sin(theta)));v=np.array((-sin(theta),0.,cos(theta)))
    P=np.array((x,b,z))
    R=[]
    for d,w,h,y in ((.0221,.0047,.00091,.03038),(.0247,.0067,.00105,.0310),
         (.0297,.0072,.00112,.0320),(.0335,.0069,.00114,.03195),
         (.0373,.0060,.00116,.03114),(.0397,.0047,.00111,.02973),(.0405,.0025,.0010,.0289)):
        R.append([P+d*a+w*cos(t)*v+(0.,y+h*sin(t),0.)
                  for j in range(40) for t in (j*2*pi/40,)])
    return loft(R)

def loop():
    Q=curve(((-.009,-.0015,.158),(-.013,-.002,.172),(-.013,.001,.190),
         (-.005,.0015,.198),(.0065,.000,.1984),(.0148,.000,.190),
         (.0159,-.001,.176),(.0115,-.002,.158),(.004,-.006,.157),(-.006,-.006,.157)))
    R=[]
    for i,p in enumerate(Q):
        D=Q[(i+1)%len(Q)]-Q[i-1];D/=np.linalg.norm(D)
        U=np.cross(D,(0.,1.,0.));U/=np.linalg.norm(U);V=np.cross(D,U)
        A=[p+.00275*sp(cos(t),.77)*U+.00057*sp(sin(t),.78)*V
           for j in range(16) for t in (j*2*pi/16,)]
        R.append(A)
    return loft(R,True)

def parts():
    A=[(ID+" softly sculpted padded bath headrest body",body(),"cloth"),
       (ID+" perimeter soft moss woven binding",welt(),"welt"),
       (ID+" separate contour seam stitches",stitches(),"stitch"),
       (ID+" closed textile drying loop with open hanging eye",loop(),"welt")]
    for i,where in enumerate(("upper left","upper right","lower left","lower right")):
        A.extend(((ID+" "+where+" true concave suction bell",cup(i),"silicone"),
                  (ID+" "+where+" attached peel tab",tab(i),"tab"),
                  (ID+" "+where+" back anchoring grommet",anchors(i),"anchor")))
    return A

def textures(out):
    D=out/"textures";D.mkdir()
    U=np.linspace(0,1,2048,dtype=np.float32)[None,:];V=U.T
    u=155*U+.059*np.sin(2*pi*168*V)
    v=168*V+.062*np.cos(2*pi*155*U)
    a=(.5+.5*np.cos(2*pi*u))**2.5;b=(.5+.5*np.cos(2*pi*v))**2.5
    parity=np.sin(pi*u)*np.sin(pi*v)
    mic=.47*np.sin(2*pi*(411*U+401*V))+.39*np.cos(2*pi*(516*U-367*V))
    val=np.maximum(a*(.84+.16*parity),b*(.84-.16*parity))
    c=.916+.11*val-.119*(1.-a)*(1.-b)+.019*mic+.021*np.sin(2*pi*(15.2*U+27.7*V))
    C=np.stack((.785*c,.702*c,.595*c),-1)
    rough=.78+.11*(1.-val)+.026*mic
    ht=.000092*val+.000018*mic+.000012*np.sin(2*pi*(614*U+543*V))
    dy,dx=np.gradient(ht,.280/2047.,.335/2047.)
    B=np.stack((-dx,-dy,np.ones_like(dx)),-1);B/=np.linalg.norm(B,axis=-1)[:,:,None]
    B=B*.5+.5
    return (
        image_from_values(ID+" cotton spacer knit portable weave",C,D/"oat-spacer-weave.png","sRGB"),
        image_from_values(ID+" cotton roughness tooth",rough,D/"oat-weave-rough.png","Non-Color"),
        image_from_values(ID+" cloth knots standardized tangent normal",B,D/"oat-weave-normal.png","Non-Color"))

def materials(out):
    for k,n,c,r,m in (
       ("cloth","warm oat sculpted mesh-covered upholstery",(.624,.524,.381),.84,.0),
       ("welt","dried sage rolled textile tape",(.176,.249,.167),.74,.0),
       ("stitch","fawn cotton seam",(.517,.396,.276),.80,.0),
       ("silicone","deep slate sage soft suction bell",(.181,.256,.201),.60,.04),
       ("tab","warm muted fern peel tab",(.267,.351,.239),.57,.02),
       ("anchor","darker hemp-backed reinforcement grommet",(.123,.184,.125),.66,.02)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.26
        if k in ("cloth","welt","stitch"):p.inputs["Sheen Weight"].default_value=.25
        M[k]=q
    nt=M["cloth"].node_tree;P=nt.nodes["Principled BSDF"]
    for j,(im,s) in enumerate(zip(textures(out),("Base Color","Roughness","Normal"))):
        n=nt.nodes.new("ShaderNodeTexImage");n.image=im
        if j==2:
            m=nt.nodes.new("ShaderNodeNormalMap");m.inputs["Strength"].default_value=.73
            nt.links.new(n.outputs["Color"],m.inputs["Color"]);nt.links.new(m.outputs["Normal"],P.inputs[s])
        else:nt.links.new(n.outputs["Color"],P.inputs[s])

def raw_mesh(n,g):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o)
    for p in d.polygons:p.use_smooth=len(p.vertices)==4
    return o

def mesh(n,g,k):
    o=raw_mesh(n,g);d=o.data;d.materials.append(M[k])
    uv=d.uv_layers.new(name="Continuous latitude woven spacer surface")
    for p in d.polygons:
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.365+y*.70*p.normal.x,.405+z/.341+y*.81*p.normal.z)
    return o

def fit_source(out,sc):
    root=out.parents[1]/"H336"
    if root.exists():
        for r in sorted(root.glob("r*"),reverse=True):
            p=r/"H336.glb"
            if not (p.is_file() and (r/"audit-blend.json").is_file() and (r/"audit-glb.json").is_file()):continue
            prior=set(sc.objects)
            bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
            O=[o for o in sc.objects if o not in prior and o.type=="MESH"]
            for o in O:o.name="Temporary "+o.name
            if len(O)!=7:raise ValueError("audited H336 reference components changed")
            bpy.context.view_layer.update()
            return O,"audited H336 "+r.name+" GLB"
    O=[]
    for n,g,k in bathtub_geometry():
        o=raw_mesh("Temporary "+n,g);O.append(o)
        m=bpy.data.materials.new("Temporary H336 style stone "+k);m.use_nodes=True
        q=m.node_tree.nodes["Principled BSDF"]
        q.inputs["Base Color"].default_value=(.524,.402,.275,1.) if k in ("basin","exterior") else (.208,.143,.097,1.)
        q.inputs["Roughness"].default_value=.59
        o.data.materials.append(m)
    bpy.context.view_layer.update()
    return O,"exact authored H336 source geometry (no audited GLB yet)"

def tree(o,m=None):
    if m is None:m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def fit(out,sc,obs,keep=False):
    bath,source=fit_source(out,sc)
    Tb=[tree(o) for o in bath]
    S=tree(next(o for o in bath if "inner stone liner" in o.name))
    probes=[]
    for i,name in enumerate(("upper left","upper right","lower left","lower right")):
        C=tree(next(o for n,o in obs.items() if name+" true concave" in n))
        x,y,z=CENTRES[i];r=.0262*(1. if i<2 else .96)
        row=[]
        for j in range(8):
            t=2*pi*j/8.
            a=x+r*cos(t);b=z+r*sin(t)
            q=C.ray_cast((a,y+.063,b),(0.,-1.,0.),.044)[0]
            if q is None:raise ValueError("actual silicone rim not present to place")
            row.append((q.x,q.y,q.z))
        probes.append(row)
    candidates=[]
    for z in (.470,.492,.513,.533,.555,.575):
        for phi in (.26,.31,.36,.41,.46,.51,.56):
            W=Matrix.Translation((0.,0.,z))@Matrix.Rotation(-phi,4,"X")
            delta=[]
            for A in probes:
                row=[]
                for q in A:
                    x,y,zz=W@Vector(q)
                    k=S.ray_cast((x,.456,zz),(0.,1.,0.),.495)[0]
                    if k is not None:row.append(k.y-y)
                delta.append(row)
            if any(len(row)!=len(probes[0]) for row in delta):continue
            y=min(min(row) for row in delta)-.00142
            score=max(min(row)-y for row in delta)+.031*abs(z-.540)
            if score<.020:
                candidates.append((score,y,z,phi,delta,W))
    for v,y,z,p,d,W in sorted(candidates,key=lambda q:q[0]):
        T=Matrix.Translation((0.,y,0.))@W
        bad=False
        for o in obs.values():
            Z=tree(o,T@o.matrix_world)
            if any(Z.overlap(t) for t in Tb):
                bad=True;break
        if bad:continue
        gap=[min(r)-y for r in d]
        if min(gap)<.0007 or max(gap)>.0130:continue
        if keep:
            for o in obs.values():o.matrix_world=T@o.matrix_world
        else:
            for o in bath:bpy.data.objects.remove(o,do_unlink=True)
        return dict(reference_fixture=source,actual_rim_probes=sum(len(r) for r in probes),
            temporary_pose_y_z_m=[round(y,6),round(z,6)],pose_pitch_deg=round(p*180/pi,4),
            minimal_gap_per_suction_lip_mm=[round(k*1e3,4) for k in gap],
            staged_geometry_intersections=0,nonfunctional_digital_mount_only=True)
    raise ValueError("no reviewed nonintersecting H336 fixture pose")

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);X=[mesh(*g) for g in parts()]
    X[0]["scope"]="Sculpted static bath headrest with four concave suckers and strap. Visible concavity, mate portions and pose only. No validated grip, stability, contact pressure, performance or health claims."
    X[0]["reference"]="Gorilla Grip Mesh Bath Pillow and Everlasting Comfort Bath Pillow official product images as type guidance. Independently authored silhouette, spacer cloth, patches and tabs. Fixture is a separate existing H336 reference."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=X[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf-8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update();O={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(O)!=16:raise ValueError(f"unexpected bath headrest parts {len(O)}")
    return sc,O

def audit(out,fmt):
    sc,obs=load(out,fmt);N0=0
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError("actual exported topology or UV changed "+n)
        N0+=len(bm.verts);bm.free()
    dim=np.ptp(np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (294.<dim[0]<342. and 102.<dim[1]<145. and 329.<dim[2]<355.):
        raise ValueError(f"unexpected headrest assembled dim {dim}")
    get=lambda s: tree(next(o for n,o in obs.items() if s in n))
    P=get("headrest body");O=get("woven binding");R=get("open hanging eye")
    if not P.overlap(O) or not P.overlap(R):raise ValueError("edge binding or separate loop no longer sewn into cushion")
    gap=[]
    for x in (-.004,0.,.005):
        for z in (.176,.184,.189):
            if R.ray_cast((x,.027,z),(0.,-1.,0.),.062)[0] is not None:
                raise ValueError("actual drying loop eye obstructed")
            gap.append(1)
    concavity=[];rims=0
    for i,n in enumerate(("upper left","upper right","lower left","lower right")):
        C=get(n+" true concave");G=get(n+" back anchoring");T=get(n+" attached peel")
        if not C.overlap(G) or not G.overlap(P) or not C.overlap(T):
            raise ValueError("actual bath suction stem, release or anchor separated "+n)
        x,y,z=CENTRES[i];rr=.0262*(1. if i<2 else .96)
        a=C.ray_cast((x,y+.069,z),(0.,-1.,0.),.065)[0]
        if a is None or not .021< a.y-y<.025:raise ValueError("suction interior center collapsed")
        for j in range(8):
            t=j*2*pi/8.
            q=C.ray_cast((x+rr*cos(t),y+.068,z+rr*sin(t)),(0.,-1.,0.),.059)[0]
            if q is None or not .0083<q.y-a.y<.0132:
                raise ValueError("cup's actual even concave lip is no longer free "+n)
            concavity.append((q.y-a.y)*1e3);rims+=1
    # Compare through-thickness readings between a central relief and lower apron.
    A=[]
    for u,v in ((0.,.019),(.39,.17),(-.39,.17),(0.,-.65),(.51,-.30),(-.51,-.30)):
        x,y,z=surf(u,v,1)
        K=P.ray_cast((x,.028,z),(0,-1,0),.16)[0]
        L=P.ray_cast((x,-.161,z),(0,1,0),.201)[0]
        if K is None or L is None or not .034<K.y-L.y<.106:
            raise ValueError("loss of sculpted frontal cushioning volume")
        A.append(K.y-L.y)
    q=fit(out,sc,obs)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as fp:
            m,v,n,l,h=struct.unpack("<4sIIII",fp.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("invalid GLB")
            D=json.loads(fp.read(l))
        M=next(o for o in D.get("materials",[]) if "mesh-covered" in o["name"])
        if len(D.get("images",[]))!=3 or any("bufferView" not in j for j in D["images"]) or "normalTexture" not in M:
            raise ValueError("spacer weave albedo, roughness or tangent PBR transport missing")
    return dict(format=fmt,world_dimensions_mm=dim.round(3).tolist(),editable_closed_meshes=len(obs),
        welded_vertices=N0,actual_open_drying_loop_rays=len(gap),actual_closed_lip_sections=rims,
        actual_cup_concavity_mm_minmax=[round(min(concavity),4),round(max(concavity),4)],
        actual_cushion_depth_probe_range_mm=[round(min(A)*1e3,3),round(max(A)*1e3,3)],
        four_bath_cup_anchors_and_tabs_joined=True,**q)

def render(out,fmt,view,px,spp):
    D=out/f"{fmt}-{view}-{px}.png"
    if D.exists():raise FileExistsError(D)
    sc,obs=load(out,fmt);cam=studio(sc)
    fl=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    p=fl.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.091,.071,.062,1.)
    p.inputs["Roughness"].default_value=.89;p.inputs["Specular IOR Level"].default_value=.22
    hy=0.;hz=.065
    if view=="mounted":
        info=fit(out,sc,obs,True);hy,hz=info["temporary_pose_y_z_m"];fl.location.z=.0020
        print("H339 temporary fit "+json.dumps(info),flush=True)
    else:
        a=-.5*pi if view=="hero" else .52*pi
        W=Matrix.Rotation(a,4,"X")
        for o in obs.values():o.matrix_world=W@o.matrix_world
        bottom=min((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)
        for o in obs.values():o.matrix_world=Matrix.Translation((0.,0.,.0003-bottom))@o.matrix_world
        fl.location.z=0.
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.82 if view!="mounted" else -1.56
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.14
    w.inputs["Color"].default_value=(.240,.209,.189,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.481,-.365+hy,.582+hz);o.data.energy=49.0 if view!="mounted" else 78.0
            o.data.size=.34;o.data.size_y=.151;o.data.color=(1.,.946,.890)
        elif o.location.y>0:
            o.location=(.408,.295+hy,.515+hz);o.data.energy=29.2 if view!="mounted" else 63.0
            o.data.size=.28;o.data.size_y=.102;o.data.color=(.877,.933,1.)
        else:
            o.location=(.432,-.366+hy,.305+hz);o.data.energy=10.3
            o.data.size=.300;o.data.size_y=.20
        orient(o,(0.,hy,hz))
    P={"hero":((.277,-.250,.369),(0.,.026,.046),.438,.885),
       "cups":((-.268,.214,.375),(0.,-.020,.042),.431,.87),
       "mounted":((.482,hy-.712,hz+.347),(0.,hy-.084,hz-.016),.591,.88)}
    pos,aim,s,r=P[view];cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(D);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","cups","mounted"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("pass the actual local project root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
