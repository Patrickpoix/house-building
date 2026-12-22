"""H368 'Nook', one dual tipped rolled-paper cotton household swab.

Both ends carry compact wound cotton windings and short genuine fibers.
Designed as a clean dry household/vanity prop with no sterilization,
medical, ear/eye use, performance or manufacturing claim.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,atan2
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H368"
Z=.00283
PAPER="oiled sage marled rolled-paper shaft"
LAP="fine regular spiral of laid paper lap"
CORE="smooth compressed cotton with wrap relief"
WIND="tightly dressed directional cotton winding architecture"
FLY="real short soft rooted cotton filaments"
TURN=16
FIBERS=612
O={}
REFS="https://www.qtips.com/pages/faq ; https://swisspers.uscotton.com/premium/cotton-swabs ; https://www.muji.us/products/cotton-buds-refill-oda57a5a"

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

def spin(x):
    return (.000112*sin(44*x+.18)+.000025*sin(190*x+.44),
            Z+.000111*sin(52*x+.8)+.000032*cos(130*x+.3))

def paper_radius(x,t):
    q=.00109-.00001*(x/.0345)**4+.000013*cos(2*t+34*x)
    return q+.000007*sin(3*t+165*x)

def paper():
    P=[]
    for x,k in ((-.03422,.70),(-.03415,.884),(-.034,.959),(-.03365,.992)):
        P.append((x,k))
    P.extend((x,1.) for x in np.linspace(-.0329,.0329,91))
    P.extend(((.03365,.994),(.03404,.975),(.03425,.886),(.03433,.714)))
    def f(x,k,t):
        y,z=spin(x);r=k*paper_radius(x,t)
        return(x,y+r*cos(t),z+r*sin(t))
    return loops(P,f,128,False)

C_PROFILE=(
(.02660,.00063),(.02710,.00077),(.02759,.00102),(.02814,.00134),(.02872,.00162),
(.02935,.00188),(.03012,.00211),(.03090,.00230),(.03174,.00245),(.03265,.00254),
(.03355,.00256),(.03445,.00248),(.03531,.00229),(.03607,.00207),(.03672,.00179),(.03727,.00147),
(.03770,.00111),(.03804,.00075),(.03828,.00042),(.03839,.00018))

def xref(s,u):
    return float(u+(0.00029*((u-.0266)/.01179) if s>0 else -.00038*((u-.0266)/.01179)))

def core_radius(s,u,t):
    Q=tuple(r for _,r in C_PROFILE)
    r=float(np.interp(u,[x for x,_ in C_PROFILE],Q))
    A=(.985 if s>0 else .946)
    B=(u-.0266)/.01179
    W=min(1.,(r/.0012)**1.65)
    r*=A*(1.+.033*sin(2*t+.7*s)+.009*cos(3*t+1.3*s+5*B))
    r+=W*(.000036*sin(37*B-3*t+.29*s)+.000022*cos(91*B-7*t-.19*s)+.000018*sin(16*B+4*t))
    return r

def core_point(s,u,t,h=0.):
    x=s*xref(s,u)
    y,z=spin(x);q=core_radius(s,u,t)+h
    delta=(u-.0266)/.01179
    y+=.000068*delta**2*cos(.92*s);z+=.000092*delta**2*sin(.86*s)
    return np.array((x,y+q*cos(t),z+q*sin(t)))

def core(s):
    U=sorted(set([x for x,r in C_PROFILE]+[float(x) for x in np.linspace(.02660,.03839,142)]))
    P=[(x,1.) for x in U]
    return loops(P,lambda x,_,t:tuple(core_point(s,x,t)),128,False)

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

def lap():
    T=np.linspace(-.02605,.02606,256)
    ts=[]
    for i,x in enumerate(T):
        t0=36.4+490.*x+2.60*sin(17*x)
        y,z=spin(x);e=sin(pi*i/(len(T)-1))**.58
        r=paper_radius(x,t0)-.000012+.000013*e
        ts.append(np.array((x,y+r*cos(t0),z+r*sin(t0))))
    return path_yarns([np.asarray(ts)],[.000013],[(0.,0.,1.)],8)

def wind_args(i,s):
    q=.5+.5*cos(1.83*i+1.1*s)
    g=.5+.5*sin(2.125*i-.55*s)
    return (.02701+.00054*q,.03738+.00043*g,2*pi*i/TURN+.18*s,10.4+(q-.5)*2.35,g)

def wind_point(args,t,s):
    x0,x1,az,n0,g=args
    u=x0+(x1-x0)*t+.000040*sin(2*pi*t)*sin(az+.2)
    w=az+s*2*pi*(n0*t+.14*sin(pi*t))+.10*sin(9*pi*t+2.22*g)
    h=-.000048+(.000071+.000016*g)*sin(pi*t)**1.27+.000014*sin(92*pi*t+.17*g)*sin(pi*t)
    return core_point(s,u,w,h)

def winding(s):
    Q=[];R=[]
    for i in range(TURN):
        S=wind_args(i,s);Q.append(np.asarray([wind_point(S,t,s) for t in np.linspace(0.,1.,402)]))
        R.append(.000018+.000004*S[-1])
    return path_yarns(Q,R,[(1.,0.,0.)]*TURN,7)

def fly_args(s):
    g=np.random.default_rng(3687 if s<0 else 8826);A=[]
    for i in range(FIBERS):
        a=2*pi*(i*.6180339887498949+g.uniform(-.003,.003))%(2*pi)
        u=g.uniform(.02760,.03719)
        h=g.uniform(.000053,.000181)
        t=g.uniform(.170,.635)
        d=g.uniform(.00019,.00091)*(1. if i%4 else -.64)
        if i%13==0:h+=.000055
        A.append((a,u,h,t,d,g.uniform(.0,1.),i))
    return A

def fly_point(s,q,t):
    a,u,h,r,d,g,i=q
    d2=t*d;th=a+s*(r*t+.129*sin(pi*t)*(g-.41))
    U=u+d2+.000090*sin(pi*t)*cos(i+.13)
    height=-.000045+h*sin(pi*t)**1.58
    return core_point(s,U,th,height)

def flyaway(s):
    C=fly_args(s)
    A=[np.asarray([fly_point(s,q,t) for t in np.linspace(0.,1.,15)]) for q in C]
    R=[.0000091+.0000051*g[-2] for g in C]
    return path_yarns(A,R,[(1.,0.,0.)]*len(A),7)

def spec():
    D=[(PAPER,"paper",2),(LAP,"lap",2)]
    for s,k in ((-1.,"left"),(1.,"right")):
       D.extend(((k+" "+CORE,"core",2),(k+" "+WIND,"wind",2*TURN),(k+" "+FLY,"fly",2*FIBERS)))
    return [(ID+" "+n,k,c) for n,k,c in D]

def parts():
    F=(paper,lap,lambda:core(-1.),lambda:winding(-1.),lambda:flyaway(-1.),
                 lambda:core(1.),lambda:winding(1.),lambda:flyaway(1.))
    for (n,k,c),g in zip(spec(),F):yield n,g(),k,c

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];v=np.linspace(0.,1.,544,dtype=np.float32)[:,None]
    p=.59+.071*np.sin(2*pi*(123*u+2*v))+.028*np.cos(2*pi*(180*u-16*v))+.02*np.sin(2*pi*(201*v+119*u))
    q=.676+.064*np.sin(2*pi*(92*u+157*v))+.029*np.sin(2*pi*(268*u-151*v))+.016*np.cos(2*pi*(195*u+199*v))
    color=np.stack((.238+.075*p,.359+.080*p,.283+.077*p),axis=-1)
    A=image_from_values(ID+" continuous eucalyptus paper cellulose",color,T/"eucalyptus-paper-color.png","sRGB")
    B=image_from_values(ID+" rolled-paper pigment surface",p,T/"paper-rough.png","Non-Color")
    C=image_from_values(ID+" dry cotton microfacet surface",q,T/"cotton-rough.png","Non-Color")
    for k,n,c,r,t,b in (
        ("paper","warm sage neutral rolled paper cellulose",(.28,.405,.327),.58,B,A),
        ("lap","faint sage slightly compressed paper lap",(.245,.351,.267),.612,B,None),
        ("core","neutral cream densely wound raw cotton",(.575,.500,.396),.76,C,None),
        ("wind","cream with a warm compact cotton roving",(.647,.556,.454),.81,C,None),
        ("fly","translucency-look warm matte cotton tips",(.689,.591,.489),.86,C,None)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=(.25 if k in ("paper","lap") else .18)
        p.inputs["Sheen Weight"].default_value=(.08 if k in ("paper","lap") else .260)
        for im,i in ((t,"Roughness"),(b,"Base Color")):
            if im:
                q=w.nodes.new("ShaderNodeTexImage");q.image=im;w.links.new(q.outputs["Color"],p.inputs[i])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H368 wound-cotton and rolled paper laid UV")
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
    P=get(B,PAPER);L=get(B,LAP)
    if not P.overlap(L):raise ValueError("paper lap must seat in actual paper stem")
    match=[]
    for s,k in ((-1.,"left"),(1.,"right")):
        C=get(B,k+" "+CORE);W=get(B,k+" "+WIND);F=get(B,k+" "+FLY)
        if not P.overlap(C):raise ValueError(f"floating wrong cotton head {k}")
        ring=[];wrap=[];pof=[];wph=[];cr=[]
        for u in (.0297,.0304,.0311,.0318,.0325,.0332,.03385):
            x=s*xref(s,u);y,z=spin(x)
            for t in np.linspace(0.,2*pi,26,endpoint=False):
                co,si=cos(t),sin(t);delta=(0.,-co,-si);p0=(x,y+.0045*co,z+.0045*si)
                p=P.ray_cast(p0,delta,.006)[0];q=C.ray_cast(p0,delta,.006)[0]
                if p is None or q is None:raise ValueError(f"false wrapped stem section {x,t}")
                g0=np.linalg.norm(np.asarray(q)-np.asarray(p))*1e3
                if not .54<g0<1.685:raise ValueError(f"shaft surprisingly exposed or pad overgrown {x,t,g0}")
                ring.append(float(g0))
        for i in range(TURN):
            A=wind_args(i,s)
            for t in (.0,.10,.24,.49,.73,.94,1.0):
                q=wind_point(A,t,s)
                ne=W.find_nearest(q)[3]
                if ne is None or ne>.000039:raise ValueError(f"physical winding missing {s,i,t}")
                if t in (0.,1.):
                    d=C.find_nearest(q)[3]
                    if d is None or not .000025<d<.000062:raise ValueError(f"did not bury winding link in actual cotton {s,i,t,d}")
                    wrap.append(d*1e3)
                else:wph.append(ne*1e3)
        for q in fly_args(s)[::8]:
            p=fly_point(s,q,0.);u=fly_point(s,q,.5);v=fly_point(s,q,1.)
            for g in (p,v):
                d=C.find_nearest(g)[3];n=F.find_nearest(g)[3]
                if d is None or n is None or not .000021<d<.000067 or n>.000027:
                    raise ValueError(f"unattached cotton end {s,q,g,d,n}")
                pof.append(d*1e3)
            d=C.find_nearest(u)[3];n=F.find_nearest(u)[3]
            if d is None or n is None or not .000001<d<.000224 or n>.000030:
                raise ValueError(f"actual loose cotton amplitude missing or too large {s,q,d,n}")
            cr.append(d*1e3)
        a=s*.041;d=(-s,0.,0.);j=0;F0=[]
        for yy in (-.00031,-.00010,.0001,.00032):
            for zz in (-.00032,-.00009,.00009,.00031):
                p0=(a,yy,Z+zz);u=P.ray_cast(p0,d,.015)[0];v=C.ray_cast(p0,d,.015)[0]
                if u is None or v is None or not .0032<(v[0]-u[0])*s<.0056:raise ValueError(f"visible shaft at closed swab tip {s,u,v}")
                F0.append((v[0]-u[0])*s*1e3);j+=1
        match.append({"end":k,"covered_shaft_radial_samples":len(ring),"covered_shaft_radial_cotton_mm":[min(ring),max(ring)],
              "verified_closed_cotton_forward_cover_samples":j,"cotton_ahead_of_paper_mm":[min(F0),max(F0)],
              "actually_modeled_helical_lay_courses":TURN,"measured_winding_anchors":len(wrap),
              "winding_buried_allowance_mm":[min(wrap),max(wrap)],"measured_winding_outer_samples":len(wph),
              "cotton_surface_fibers":FIBERS,"rooted_fiber_endpoint_checks":len(pof),"measured_embedded_fiber_end_mm":[min(pof),max(pof)],
              "fine_fiber_surface_midpoint_check_count":len(cr),"fine_fiber_surface_midpoint_height_mm":[min(cr),max(cr)]})
    return {"actual_bilateral_profiles":match}

def audit(out,fmt):
    sc,OB=load(out,fmt);target={n:c for n,k,c in spec()}
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-16 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid closed independent rolled or fiber mesh group {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)));del V
    dm=np.ptp(A,axis=0)*1e3
    if not (76.1<dm[0]<77.3 and 4.8<dm[1]<5.8 and 4.8<dm[2]<5.8):
        raise ValueError(f"unexpected whole cotton swab bounds {dm}")
    result=assess({n:tree(o) for n,o in OB.items()})
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("glTF independent swab body and packed finish textures missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"dry_swab_bounds_mm":np.round(dm,6).tolist(),
            **result,"scope":"dry prop geometry, no sterilization, hygiene, bodily use or materials/procedure testing"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="One double cotton-ended rolled-paper swab prop only. Actual fiber geometry, no sterilization, cosmetic, body, hygiene or manufacturing assertions."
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
    z=min(float((o.matrix_world@v.co)[2]) for o in OB.values() for v in o.data.vertices)
    floor.location.z=z-.000083
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.064,.046,.035,1.)
    p.inputs["Roughness"].default_value=.875;p.inputs["Specular IOR Level"].default_value=.16
    V={"hero":((.034,-.096,.092),(.001,.000,.0027),.094,.63,-2.12,.071),
       "bud":((.048,-.024,.019),(.0328,.000,.0025),.020,.80,-2.00,.017),
       "lap":((-.029,-.035,.017),(-.0258,.000,.0026),.033,.78,-1.98,.023),
       "fiber":((.039,-.024,.011),(.0335,-.0008,.0030),.0139,.73,-2.07,.014)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.160;k.inputs["Color"].default_value=(.268,.232,.197,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.05,-.61,.82) if view=="hero" else (-1.07,-.61,.38)
            l.data.energy=1275*side;l.data.size=.93*s0;l.data.size_y=.42*s0
            l.data.color=(1.,.883,.800)
        elif l.location.y>0:
            o=(.77,.84,.94);l.data.energy=1230*side;l.data.size=.86*s0;l.data.size_y=.49*s0
            l.data.color=(.887,.934,1.)
        else:
            o=(1.13,-.81,.42);l.data.energy=343*side;l.data.size=.94*s0;l.data.size_y=.37*s0
            l.data.color=(1.,.937,.878)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","bud","lap","fiber"),default="hero")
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
