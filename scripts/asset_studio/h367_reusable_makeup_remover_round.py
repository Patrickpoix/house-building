"""H367 'Lito', a reusable sewn facial cleansing textile round.

One reversible, unpadded two-ply cotton cloth with distinct tall loop and
low smooth knit faces and a continuous sewn wrap. There is no cosmetic
powder, stuffed cushion, finger ribbon, glued padding or expendable
pad dispenser. Digital fibre and sewing geometry, no skin/product testing.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,atan2
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H367"
TOP="oat cotton loop face foundation"
LOW="mist rose low knit face foundation"
TOP_Y="true raised oat terry pile yarn arches"
LOW_Y="true fine reverse jersey knit yarn arches"
BIND="continuous clay woven wrap binding"
SEWN="interlocking warm umber sewn overedge threads"
RADIUS=.04170
MID=.00228
COUNT=214
O={}
REFS="https://www.cheekywipes.com/makeup-removing-pads-for-micellar-water-lotion-cleansing/make-up-pads-exfoliating.html ; https://www.bambaw.com/collections/all/products/reusable-makeup-remover-pads"

def loops(P,fn,n=192,close=True):
    V=[fn(z,r,2*pi*a/n) for z,r in P for a in range(n)];F=[];U=[]
    J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for j in range(n):
                k=(j+1)%n;F.append((i*n+j,i*n+k,c))
                U.append(tuple((.5+.453*cos(2*pi*t/n),.5+.453*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return V,F,U

def weave_warp(x,y):
    u=x/.0417;v=y/.0417
    r=min(1.,sqrt(u*u+v*v))
    a=atan2(y,x)
    return (.000123*sin(2.45*u+1.85*v)+.000084*cos(3.48*u-2.22*v+.4)
            +.000098*r*r*cos(5*a+.5)+.000036*r**6*sin(27*a+.21))

def r_shape(r,a):
    return r+(r/RADIUS)**4*(.000115*cos(3*a-.49)+.00007*sin(5*a+.41))

U_PROF=((.003510,.0010),(.003510,.0042),(.003501,.0080),(.003493,.0130),(.003481,.0192),
 (.003460,.0260),(.003426,.0318),(.003363,.03617),(.003280,.03850),(.003174,.03948),
 (.002998,.04009),(.002807,.04046),(.002562,.04067),(.002304,.04062),(.002081,.04020),
 (.001884,.03955),(.001780,.03760),(.001738,.0330),(.001710,.0255),(.001710,.0145),(.001710,.0051))
L_PROF=((.000832,.0010),(.000832,.0042),(.000838,.0081),(.000848,.0130),(.000859,.0192),
 (.000873,.0261),(.000908,.0318),(.000948,.03610),(.001012,.03842),(.001116,.03951),
 (.001261,.04012),(.001446,.04053),(.001653,.04068),(.001907,.04065),(.002141,.04039),
 (.002295,.03981),(.002349,.03762),(.002395,.033),(.002426,.0255),(.002429,.0162),(.002429,.0054))

def surface_z(x,y,up):
    a=atan2(y,x);r=sqrt(x*x+y*y)
    q=r-(r/RADIUS)**4*(.000115*cos(3*a-.49)+.00007*sin(5*a+.41))
    P=U_PROF if up else L_PROF
    return float(np.interp(q,[b for z,b in P[:12]],[z for z,b in P[:12]]))+weave_warp(x,y)

def backing(up):
    P=U_PROF if up else L_PROF
    def t(z,r,a):
        g=r_shape(r,a);x=g*cos(a);y=g*sin(a)
        return (x,y,z+weave_warp(x,y))
    V,F,U=loops(P,t,288,False)
    U=[tuple(((V[i][0]+.043)/.086,(V[i][1]+.043)/.086) for i in f) for f in F]
    return V,F,U

def binding():
    P=((.00273,.03854),(.00303,.03867),(.00325,.03901),(.00334,.03956),
       (.00334,.04014),(.003263,.04064),(.003131,.04111),(.002944,.04143),
       (.002694,.04165),(.002389,.04170),(.002080,.04165),(.001783,.04153),
       (.001502,.04137),(.001247,.04102),(.001089,.04051),(.000997,.03998),
       (.001012,.03937),(.001118,.03894),(.001318,.03868),(.001563,.03851),
       (.001780,.03864),(.001846,.03901),(.001880,.03954),(.002030,.03992),
       (.002253,.03989),(.002462,.03951),(.002598,.03884))
    def fx(z,r,a):
        A=r_shape(r,a)+.000017*cos(a*COUNT*2.)
        x=A*cos(a);y=A*sin(a)
        return(x,y,z+weave_warp(x,y))
    return loops(P,fx,COUNT*3)

def sites(up):
    G=[]
    sx,sy=(.00125,.00112) if up else (.00119,.00132)
    tx=.10 if up else 1.31
    for j in range(-39,40):
        for i in range(-39,40):
            xx=sx*(i+.44*(j%2));yy=sy*j
            t=tx+.019*sin(.6*j)
            x=xx*cos(t)-yy*sin(t);y=xx*sin(t)+yy*cos(t)
            if x*x+y*y>(.03768 if up else .03789)**2:continue
            theta=t+(.17 if up else .086)*sin(i*.81+j*2.1)+.051*cos(.554*j-2.1*i)
            s=.5+.5*cos(i*1.414+j*2.589)
            w=(.000305+.000061*s) if up else (.000335+.000040*s)
            H=(.000746+.000192*s) if up else (.000452+.000108*s)
            G.append((x,y,theta,w,H,s))
    return G

def shape(t,site,up):
    x,y,a,w,H,s=site
    u=-w*cos(pi*t);v=(.000078+.000046*s)*sin(pi*t)*sin(2*pi*t+.78) if up else .000049*sin(pi*t)*sin(2*pi*t+.36)
    x0=x+u*cos(a)-v*sin(a);y0=y+u*sin(a)+v*cos(a)
    sign=1. if up else -1.
    z=surface_z(x0,y0,up)+sign*(-.000170+H*(sin(pi*t)**1.20))
    return np.array((x0,y0,z))

def path_yarns(qs,rad,orientations,n):
    # Each fiber is a near-circular compact yarn bundle with a fine twist,
    # not a flat card, procedural shader height or disconnected louvers.
    V=[];F=[];U=[]
    for k,A in enumerate(qs):
        J=len(A);B=len(V);d=np.diff(A,axis=0)
        T=np.vstack((d[0],d[:-1]+d[1:],d[-1]));T/=np.linalg.norm(T,axis=1)[:,None]
        vectors=np.asarray(orientations[k]);base=vectors-T*np.dot(T,vectors)[:,None];base/=np.linalg.norm(base,axis=1)[:,None]
        U0=np.cross(T,base)
        g0=np.arange(n,dtype="float64")*(2*pi/n)
        g=np.arange(J,dtype="float64")[:,None]
        t0=.09*sin(k*1.65);angles=g0[None,:]+0.*g
        fun=1.+.065*np.sin(3.*angles+.88*g+t0)+.031*np.cos(5.*angles-.53*g+2*t0)
        rho=rad[k]*fun*(.81+.19*np.sin(pi*np.arange(J)/(J-1.)))[:,None]
        points=A[:,None,:]+rho[:,:,None]*(base[:,None,:]*np.cos(angles)[:,:,None]+U0[:,None,:]*np.sin(angles)[:,:,None])
        V.extend(map(tuple,points.reshape(-1,3)))
        for i in range(J-1):
            for j in range(n):
                a=(j+1)%n
                F.append((B+i*n+j,B+i*n+a,B+(i+1)*n+a,B+(i+1)*n+j))
                u=(k%7)*.071;v=(k%11)*.061
                U.append(((u+.24*j/n,v+.31*i/(J-1)),(u+.24*(j+1)/n,v+.31*i/(J-1)),
                          (u+.24*(j+1)/n,v+.31*(i+1)/(J-1)),(u+.24*j/n,v+.31*(i+1)/(J-1))))
        for i in (0,J-1):
            t=len(V);V.append(tuple(A[i]))
            for j in range(n):
                F.append((B+i*n+j,B+i*n+(j+1)%n,t))
                U.append(((j/n,.5),((j+1)/n,.72),(.5,.8)))
    return V,F,U

def pile(up):
    H=sites(up);J=16 if up else 12
    Q=[[shape(t0,a,up) for t0 in np.linspace(0.,1.,J)] for a in H]
    return path_yarns([np.asarray(x) for x in Q],
           [(.000075+.000014*q[-1]) if up else (.000058+.000010*q[-1]) for q in H],
           [(-sin(q[2]),cos(q[2]),0.) for q in H],8 if up else 7)

def stitch_path(i,t):
    a=2*pi*i/COUNT-.017
    h=.5+.5*cos(a*2)
    # Smooth hand-vision lock trace: it bends over the edge between
    # actual penetrating exits, outermost fluff is not sealed by paint.
    r=.03877+.00317*sin(pi*t)**.986
    z=.00312-.00194*t+.000111*sin(2*pi*t+.16)
    a+=.014*(t-.5)+.0013*sin(pi*t)*cos(i*.55)
    a+=.0015*sin(pi*t)*sin(2*pi*t)
    r=r_shape(r,a);x=r*cos(a);y=r*sin(a)
    return np.asarray((x,y,z+weave_warp(x,y)))

def stitching():
    Q=[np.asarray([stitch_path(i,t) for t in np.linspace(0.,1.,23)]) for i in range(COUNT)]
    return path_yarns(Q,[.000108+.000013*sin(i*.62) for i in range(COUNT)],
        [(-sin(i*2*pi/COUNT-.017),cos(i*2*pi/COUNT-.017),0.) for i in range(COUNT)],9)

def spec():
    nu=len(sites(True));nl=len(sites(False))
    return [(ID+" "+n,k,e) for n,k,e in ((TOP,"top",2),(LOW,"low",2),(BIND,"bind",0),
            (SEWN,"stitch",2*COUNT),(TOP_Y,"tyarn",2*nu),(LOW_Y,"lyarn",2*nl))]

def parts():
    G=(lambda:backing(True),lambda:backing(False),binding,stitching,lambda:pile(True),lambda:pile(False))
    for (n,k,e),g in zip(spec(),G):yield n,g(),k,e

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1152,dtype=np.float32)[None,:];v=np.linspace(0.,1.,1152,dtype=np.float32)[:,None]
    h0=np.sin(2*pi*(127*u+.182*np.sin(2*pi*94*v)))*np.sin(2*pi*(94*v+.179*np.sin(2*pi*127*u)))
    h1=np.cos(2*pi*(111*u+92*v))*.18+np.sin(2*pi*(252*u-211*v))*.101+np.cos(2*pi*(337*u+292*v))*.092
    q=.35*h0+h1
    g,hz=np.gradient(q)
    k=np.ones_like(g);r=np.sqrt(1.0+9.*(g*g+hz*hz))
    N=np.stack((.5-1.5*hz/r,.5+1.5*g/r,.5+.5*k/r),axis=-1)
    A=image_from_values(ID+" warp cotton weave roughness",.741+.080*q,T/"cotton-face-rough.png","Non-Color")
    B=image_from_values(ID+" cotton warp surface normals",N,T/"cotton-micro-normal.png","Non-Color")
    c0=.660+.042*np.sin(2*pi*(174*u+.62*v))+.044*np.cos(2*pi*(126*v+31*u))
    C=image_from_values(ID+" yarn twist shape roughness",c0,T/"cotton-thread-rough.png","Non-Color")
    for code,n,c,m,rough,tex,nm in (
        ("top","warm soft oat woven face base",(.447,.356,.264),.005,.72,A,B),
        ("low","burnished pale rose cotton backing ground",(.330,.130,.102),.002,.70,A,B),
        ("bind","anchoring terracotta edge woven band",(.220,.077,.055),.005,.64,C,None),
        ("stitch","restrained dark antique copper cotton stitches",(.450,.195,.126),.001,.66,C,None),
        ("tyarn","warm oatmeal long loop cotton strand",(.572,.460,.339),.005,.73,C,None),
        ("lyarn","soft muted clay rose low cotton jersey",(.390,.161,.124),.002,.66,C,None)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        p=f.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.22;p.inputs["Sheen Weight"].default_value=.27
        p.inputs["Sheen Roughness"].default_value=.74
        w=f.node_tree;t=w.nodes.new("ShaderNodeTexImage");t.image=tex;w.links.new(t.outputs["Color"],p.inputs["Roughness"])
        if nm:
            q=w.nodes.new("ShaderNodeTexImage");q.image=nm
            j=w.nodes.new("ShaderNodeNormalMap");j.inputs["Strength"].default_value=.45
            w.links.new(q.outputs["Color"],j.inputs["Color"]);w.links.new(j.outputs["Normal"],p.inputs["Normal"])
        O[code]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H367 dense laid cotton face and yarn axis UV")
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

def get(O,k):
    p=[o for n,o in O.items() if k in n]
    if len(p)!=1:raise ValueError(f"missing or duplicate {k}")
    return p[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def assess(B):
    U=get(B,TOP);L=get(B,LOW);S=get(B,BIND)
    if not (S.overlap(U) and S.overlap(L)):raise ValueError("actual seam fails to capture both textile plies")
    thick=[]
    for x in np.linspace(-.025,.025,11):
        for y in np.linspace(-.025,.025,11):
            p=U.ray_cast((x,y,.0060),(0.,0.,-1.),.007)[0]
            q=L.ray_cast((x,y,-.0020),(0.,0.,1.),.008)[0]
            if p is None or q is None or not .00222<p[2]-q[2]<.00299:
                raise ValueError(f"cloth core missing or inflated into a cushion {x,y,p,q}")
            thick.append((p[2]-q[2])*1e3)
    result=[]
    for u,k,b in ((True,TOP_Y,U),(False,LOW_Y,L)):
        f=get(B,k);roots=[];alts=[];tests=0;d0=1. if u else -1.
        qv=(0.,0.,-d0)
        for i,g in enumerate(sites(u)):
            if i%31!=0:continue
            for t in (0.,1.):
                p=shape(t,g,u);q=b.ray_cast((p[0],p[1],p[2]+.003*d0),qv,.005)[0]
                if q is None:raise ValueError(f"unable to check actual loop anchoring at {p}")
                q2=f.find_nearest(p)[3]
                if q2 is None or q2>.00011 or not .00009<(q[2]-p[2])*d0<.00027:
                    raise ValueError(f"actual cotton mesh lacks a buried root {u,p,q,q2}")
                roots.append((q[2]-p[2])*d0*1e3)
            p=shape(0.5,g,u)
            near=f.find_nearest(p)[3]
            ts=b.ray_cast((p[0],p[1],p[2]+.002*d0),qv,.006)[0]
            if ts is None or near is None or near>.00011:raise ValueError(f"strand apex missing after reopen {u,i}")
            h=(p[2]-ts[2])*d0*1e3
            if not (.53<h<.81 if u else .25<h<.46):raise ValueError(f"indistinct relative cotton pile depth {u,h}")
            alts.append(h);tests+=1
        result.append({"loops":len(sites(u)),"tested_peak_count":tests,"tested_root_points":len(roots),"seated_root_mm":[min(roots),max(roots)],
                       "face_depth_below_yarn_peak_mm":[min(alts),max(alts)]})
    F=get(B,SEWN);caught=0;over=0
    for i in range(0,COUNT,3):
        p=stitch_path(i,.0);q=stitch_path(i,1.);m=stitch_path(i,.5)
        for idx,v in enumerate((p,q,m)):
            near=F.find_nearest(v)[3]
            if near is None or near>.00016:raise ValueError("missing regular edge seam stitch")
            if idx<2:
                c=S.find_nearest(v)[3]
                if c is None or c>.00032:raise ValueError(f"edge yarn endpoint floating {i,idx,c}")
                caught+=1
            else:over+=1
    return {"two_sewn_cotton_face_layers":True,"face_to_face_cloth_gauge_rays":len(thick),
            "sewn_cloth_substrate_gauge_mm":[min(thick),max(thick)],
            "tall_loop_face_evidence":result[0],"low_jersey_face_evidence":result[1],
            "visible_continuous_cotton_overedge_stitches":COUNT,
            "measured_stitch_catch_endpoints":caught,"measured_outer_stitch_centers":over}

def audit(out,fmt):
    sc,OB=load(out,fmt);target={n:c for n,k,c in spec()}
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid independent stitched textile group {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)));del V
    dm=np.ptp(A,axis=0)*1e3
    if not (82.8<dm[0]<85.7 and 82.8<dm[1]<85.7 and 3.60<dm[2]<5.25):
        raise ValueError(f"unexpected round textile bounds {dm}")
    q=assess({n:tree(o) for n,o in OB.items()})
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("glTF independent cotton geometry or portable finish maps missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"dry_textile_round_bounds_mm":np.round(dm,6).tolist(),
            **q,"scope":"digital two-ply cloth model, not tested for actual washing, exfoliation or skin effects"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Single unpadded double-faced reusable cleaning pad; separate knit depths and actual overedge sewn yarn. No formulation, wash or dermal claims."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    if view=="back":
        # Same original through-face mesh turned over only for photography.
        M=Matrix.Translation((0.,0.,2.*MID))@Matrix.Rotation(pi,4,"X")
        for o in OB.values():o.matrix_world=M@o.matrix_world
        bpy.context.view_layer.update()
    z=min(float((o.matrix_world@v.co)[2]) for o in OB.values() for v in o.data.vertices)
    floor.location.z=z-.00015
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.099,.069,.049,1.) if view!="back" else (.111,.093,.071,1.)
    p.inputs["Roughness"].default_value=.91;p.inputs["Specular IOR Level"].default_value=.15
    V={"hero":((-.054,-.085,.123),(.000,0.,.002),.100,.89,-1.69,.071),
       "seam":((.045,-.091,.025),(.014,-.032,.003),.039,.82,-1.68,.043),
       "back":((-.076,-.093,.111),(.000,0.,.002),.109,.83,-1.63,.069),
       "loops":((.019,-.056,.021),(.004,-.013,.003),.024,.81,-1.69,.030)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.154;k.inputs["Color"].default_value=(.252,.214,.178,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.04,-.42,.80) if view in ("hero","back") else (-1.13,-.54,.37)
            l.data.energy=1245*side;l.data.size=.92*s0;l.data.size_y=.39*s0
            l.data.color=(1.,.901,.819)
        elif l.location.y>0:
            o=(.67,.90,.89);l.data.energy=1005*side;l.data.size=.82*s0;l.data.size_y=.39*s0
            l.data.color=(.876,.932,1.)
        else:
            o=(1.21,-.96,.42);l.data.energy=346*side;l.data.size=.94*s0;l.data.size_y=.36*s0
            l.data.color=(1.,.937,.867)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","seam","back","loops"),default="hero")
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
