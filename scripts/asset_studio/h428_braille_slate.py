"""H428 / Nacre: hinged three-line Braille slate with pocket stylus.
Class / six position writing reference: https://www.brailleauthority.org/use-braille-slate-and-stylus
and https://www.aph.org/blog/learning-to-braille-with-a-slate-and-stylus-pop-it-braille-basics/
Original visual study with geometric alignment. No embossing force or assistive standard
compliance claim. Uncontracted English sample 'home' appears only in a photo.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|read [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H428"
BASE="01 Almond anodized anvil with 288 recesses"
GUIDE="02 Mauve top frame with 48 six dot writing windows"
AXLE="03 Continuous brass piano hinge axle"
HARD=("04 Fixed hinge near barrel","05 Mobile hinge mid barrel","06 Fixed hinge far barrel")
PINS=tuple("0"+str(k+7)+" Registration pin "+str(k+1) for k in range(3))+("10 Registration pin 4",)
POINT="11 Rounded paper embossing stylus point"
FERRULE="12 Brass capture ferrule"
GRIP="13 Waxed ash cushioned stylus grip"
MA="Satin champagne anodized aluminum"
MG="Heather matte mineral powder coat"
MH="Soft toned brass hardware"
MP="Polished nickel stylus tip"
MW="Honey ash with pores and longitudinal grain"
HINGE=(-61.7,0.,3.86)
XS=np.arange(16)*6.140-46.05
YS=np.array([-9.67,0.,9.67])
PX=np.array([-54.26,54.26])
REG=[(x,y) for y in (YS[0],YS[-1]) for x in PX]
DOTX=np.sort(np.r_[XS-1.17,XS+1.17])
DOTY=np.sort(np.r_[YS-2.34,YS,YS+2.34])
ORDER={"h":(1,2,5),"o":(1,3,5),"m":(1,3,4),"e":(1,5)}
POCKET=np.array([19.,-31.2,8.64])
E=6

class Patch:
    def __init__(self,uv=(120.,42.),uv_mode=0):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv;self.mode=uv_mode
    def vertex(self,p):
        h=tuple(round(float(k),7) for k in p)
        if h not in self.I:self.I[h]=len(self.P);self.P.append(h)
        return self.I[h]
    def face(self,pts,uv=None):
        self.F.append(tuple(self.vertex(p) for p in pts))
        if uv is None:
            self.U.extend((.5+p[0]/self.uv[0],.5+p[1]/self.uv[1]) for p in pts)
        else:self.U.extend(uv)
    def pair(self,a,b,ringuv=None):
        n=len(a)
        for j in range(n):
            k=(j+1)%n
            if ringuv is None:
                self.face((a[j],a[k],b[k]));self.face((a[j],b[k],b[j]))
            else:
                u,v=ringuv
                d=j/n;e=(j+1)/n
                self.face((a[j],a[k],b[k]),((u,d),(u,e),(v,e)))
                self.face((a[j],b[k],b[j]),((u,d),(v,e),(v,d)))
    def fan(self,a,z=None,c=None):
        p=np.mean(a,axis=0) if c is None else np.array(c)
        if z is not None:p[2]=z
        for j in range(len(a)):self.face((p,a[j],a[(j+1)%len(a)]))
    def result(self):
        return np.asarray(self.P),self.F,self.U

def strip(u,v):
    return np.concatenate([np.linspace(a,b,E,endpoint=False) for a,b in zip(u[:-1],u[1:])]+[np.array([u[-1]])])

def edge(a,b,c,d):
    T=np.arange(E)/E
    return np.r_[np.c_[a+(b-a)*T,np.full(E,c)],np.c_[np.full(E,b),c+(d-c)*T],
                 np.c_[b-(b-a)*T,np.full(E,d)],np.c_[np.full(E,a),d-(d-c)*T]]

def zring(A,z):
    return np.c_[A,np.full(len(A),z)]

def normalized():
    return edge(-1.,1.,-1.,1.)

def circular(r,x,y,z):
    T=normalized();T=T/np.linalg.norm(T,axis=1)[:,None]
    return np.c_[x+T[:,0]*r,y+T[:,1]*r,np.full(len(T),z)]

def boundaries(C,low,high):
    return np.r_[low,(C[:-1]+C[1:])/2,high]

def outer_grid(a,b):
    x=strip(a,b);y=strip(b,a)
    return np.r_[np.c_[x[:-1],np.full(len(x)-1,y[0])],np.c_[np.full(len(y)-1,x[-1]),y[:-1]],
      np.c_[x[:0:-1],np.full(len(x)-1,y[-1])],np.c_[np.full(len(y)-1,x[0]),y[:0:-1]]]

def outline(P,rx,ry,r,z):
    A=np.array(P,float)
    A[:,0]*=rx/max(abs(A[:,0]));A[:,1]*=ry/max(abs(A[:,1]))
    K=np.array([rx-r,ry-r])
    C=np.clip(A,-K,K);Q=A-C
    sel=np.linalg.norm(Q,axis=1)>r
    A[sel]=C[sel]+Q[sel]/np.linalg.norm(Q[sel],axis=1)[:,None]*r
    return zring(A,z)

def anvil():
    sx=boundaries(DOTX,-56.8,56.8);sy=boundaries(DOTY,-17.2,17.2)
    Q=Patch();z=3.58
    for i,x in enumerate(DOTX):
        for j,y in enumerate(DOTY):
            a=zring(edge(sx[i],sx[i+1],sy[j],sy[j+1]),z)
            for rr,h in ((.906,z),(.806,3.523),(.691,3.419),(.555,3.273),(.379,3.132),(.184,3.048)):
                L=circular(rr,x,y,h);Q.pair(a,L);a=L
            Q.fan(a,c=(x,y,3.018))
    O=outer_grid(sx,sy);a=zring(O,z)
    for rx,ry,r,h in ((59.82,20.63,3.32,3.58),(60.56,21.32,3.78,3.384),
        (60.95,21.69,4.02,2.996),(60.95,21.69,4.02,.936),(60.64,21.39,3.83,.476),
        (59.89,20.64,3.44,.260)):
        L=outline(O,rx,ry,r,h);Q.pair(a,L);a=L
    Q.fan(a,z=.260)
    return Q.result()

def window(x,y,kind,z,scale=1.):
    if kind=="pin":return circular(.895*scale,x,y,z)
    q=normalized();q=q/(np.sum(abs(q)**6.6,axis=1)**(1/6.6))[:,None]
    yy=3.83*q[:,1]*scale
    xx=2.455*q[:,0]*scale*(1.+.039*np.cos(math.tau*yy/2.34))
    return np.c_[x+xx,y+yy,np.full(len(q),z)]

def top_frame():
    XX=np.r_[PX[0],XS,PX[1]];YG=YS
    sx=boundaries(XX,-56.0,56.0);sy=boundaries(YG,-17.4,17.4)
    Q=Patch();Z1=6.72;Z0=4.05
    for i,x in enumerate(XX):
        for j,y in enumerate(YG):
            T=edge(sx[i],sx[i+1],sy[j],sy[j+1])
            a=zring(T,Z1);b=zring(T,Z0)
            if i in (0,len(XX)-1) and j==1:
                Q.fan(a,c=(x,y,Z1));Q.fan(b,c=(x,y,Z0));continue
            k="pin" if i in (0,len(XX)-1) else "dot"
            for z,s in ((Z1,1.10),(Z1-.222,1.026),(Z1-.464,1.),(Z0+.35,1.),(Z0+.125,1.026),(Z0,1.09)):
                L=window(x,y,k,z,s);Q.pair(a,L);a=L
            Q.pair(a,b)
    O=outer_grid(sx,sy);a=zring(O,Z1)
    for rx,ry,r,z in ((59.65,20.61,3.61,Z1),(60.29,21.17,3.81,6.575),(60.64,21.47,4.03,6.21),
            (60.64,21.47,4.03,4.57),(60.35,21.20,3.88,4.21),(59.73,20.56,3.49,Z0)):
        L=outline(O,rx,ry,r,z);Q.pair(a,L);a=L
    Q.pair(a,zring(O,Z0))
    return Q.result()

def lathe(profiles,origin=(0.,0.,0.),orient="Z",tube=False,grip=False):
    Q=Patch();T=np.arange(80)*math.tau/80
    C=np.cos(T);S=np.sin(T);A=[]
    for rr,z in profiles:
        r=rr*(1.+.088*np.cos(3*T+.30)) if grip else rr
        x=r*C;y=r*S*(.92 if grip else 1.)
        L=np.c_[x,y,np.full(len(T),z)] if orient=="Z" else np.c_[x,np.full(len(T),z),y]
        A.append(L+np.asarray(origin))
    for i in range(len(A) if tube else len(A)-1):
        j=(i+1)%len(A);Q.pair(A[i],A[j],(i/(len(A)-1),j/(len(A)-1)) if grip else None)
    if not tube:
        Q.fan(A[0]);Q.fan(A[-1])
    return Q.result()

def textures(out):
    rng=np.random.default_rng(42845)
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    m=lattice(rng,46);f=lattice(rng,629)
    coated=(1.+.040*m+.020*f)[...,None]*np.array([.456,.306,.342],np.float32)
    G=material(out,MG,coated,.563+.040*m+.012*f,.0019*m+.0052*f,122.)
    a=lattice(rng,20);b=lattice(rng,113);s=lattice(rng,422);d=lattice(rng,623)
    k=v+.013*np.sin(math.tau*(1.18*u+.31))+.019*np.cos(math.tau*(.31*u+.75*v))
    grain=np.sin(math.tau*(26.*k+.17*a+.064*b))
    pores=np.exp(-7.8*abs(np.sin(math.tau*(71.*k+.15*a+.19*b))))*(.56+.42*s)
    W=(1.+.065*grain+.064*a+.035*b-.087*pores+.013*d)[...,None]*np.array([.614,.428,.269],np.float32)
    return G,material(out,MW,W,.51+.026*b+.012*d,.0068*grain-.0081*pores+.002*d,39.)

def solid(n,c,r,v=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=v
    return a

def mesh(n,data,mat,soft=True):
    P,F,U=data
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid mesh "+n)
    m.materials.append(mat);m.uv_layers.new(name="Nacre physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in m.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def handle_pose(which):
    if which=="pocket":return Matrix.Translation(tuple(POCKET*.001))@Matrix.Rotation(math.pi/2,4,"Y")
    x,y=XS[-2]+1.17,YS[1]+2.34
    return Matrix.Translation((x*.001,y*.001,.00383))

def assemble(out):
    G,W=textures(out)
    A=solid(MA,(.657,.566,.408),.342,.60);H=solid(MH,(.494,.391,.249),.330,.74)
    P=solid(MP,(.507,.507,.483),.278,.78)
    mesh(BASE,anvil(),A,False);mesh(GUIDE,top_frame(),G,False)
    mesh(AXLE,lathe(((.85,-17.8),(1.03,-17.59),(1.06,-17.36),(1.06,17.36),(1.03,17.59),(.85,17.8)),HINGE,"Y"),H)
    for n,l,r in zip(HARD,(-16.40,-5.86,6.22),(-6.25,5.88,16.45)):
        prof=((2.67,l),(3.00,l+.31),(3.13,l+.55),(3.13,r-.55),(3.00,r-.31),(2.67,r),
              (1.20,r),(1.14,r-.21),(1.14,l+.21),(1.20,l))
        mesh(n,lathe(prof,HINGE,"Y",True),G if n==HARD[1] else A)
    for n,(x,y) in zip(PINS,REG):
        stack=((.594,3.17),(.681,3.31),(.681,4.68),(.631,5.02),(.51,5.19),(.305,5.32),(.132,5.38))
        mesh(n,lathe(stack,(x,y,0.)),H)
    objects=(mesh(POINT,lathe(((.115,0.),(.326,.080),(.458,.221),(.518,.441),(.541,.641),
              (.582,5.64),(.694,7.24),(1.75,8.86),(1.82,10.52))),P),
        mesh(FERRULE,lathe(((1.59,8.12),(2.04,8.30),(2.30,8.85),(2.79,10.87),
              (3.06,12.14),(2.85,13.66),(2.44,14.23))),H),
        mesh(GRIP,lathe(((2.43,12.41),(3.05,13.06),(4.13,14.14),(5.32,16.32),
              (6.97,19.25),(8.22,22.47),(8.67,26.12),(8.12,29.23),
              (6.94,32.50),(5.74,35.13),(4.13,37.05),(2.51,38.54),
              (1.48,38.92),(.75,39.08)),grip=True),W))
    for o in objects:o.matrix_world=handle_pose("pocket")
    # Rest the stored stylus directly on a flat tabletop without touching the slate.
    bpy.context.view_layer.update()
    z=min((o.matrix_world@p.co).z for o in objects for p in o.data.vertices)
    for o in objects:o.matrix_world=Matrix.Translation((0.,0.,.00021-z))@o.matrix_world

def expected():
    return {BASE:MA,GUIDE:MG,AXLE:MH,HARD[0]:MA,HARD[1]:MG,HARD[2]:MA,POINT:MP,FERRULE:MH,GRIP:MW,**{n:MH for n in PINS}}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def actual(o,name,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=name or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Wrong actual material or UV on "+o.name)
    if fmt=="blend" and name in (MG,MW):
        I=[q.image for q in mats[0].node_tree.nodes if q.type=="TEX_IMAGE" and q.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed texture "+name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not k.is_manifold for k in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    n=sum(not k.is_manifold or not k.is_contiguous for k in b.edges)
    a=sum(f.calc_area()<1.e-14 for f in b.faces);vol=b.calc_volume(signed=True)
    if n or a or vol<=0:raise ValueError("Bad actual part "+str((o.name,n,a,vol)))
    P=np.array([tuple(p.co) for p in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def hit(T,p,d=(0,0,-1),l=17.):
    w,_,_,a=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if w is None else np.array(tuple(w))*1000.

def sample(text):
    return [(i,(d-1)//3,(d-1)%3) for i,c in enumerate(text) for d in ORDER[c]]

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};ex=expected()
    if set(O)!=set(ex):raise ValueError("Missing independent slate component")
    M={n:actual(o,ex[n],fmt) for n,o in O.items()}
    P,A=M[BASE];J,T=M[GUIDE]
    f=[];span=[]
    for x in DOTX:
        for y in DOTY:
            for dX,dY in ((0.,0.),(-.49,0.),(.49,0.),(0.,-.49),(0.,.49)):
                if hit(T,(x+dX,y+dY,8.0),l=4.05) is not None:
                    raise ValueError("Guided stylus path obstructed "+str((x,y,dX,dY)))
            center=hit(A,(x,y,7.0))[2]
            wall=hit(A,(x+.499,y,7.0))[2]
            land=hit(A,(x+1.049,y,7.0))[2]
            if not (3.012<center<3.026 and .177<wall-center<.332 and 3.571<land<3.590):
                raise ValueError("Anvil lacks true rounded emboss depression "+str((x,y,center,wall,land)))
            f.append(land-center)
    for x,y in REG:
        a=hit(T,(x,y,8.),l=4.2);b=hit(T,(x+.98,y,8.),l=4.2)
        if a is not None or b is None:raise ValueError("Registration eye is not a through opening")
        n=PINS[len(span)];Q,N=M[n]
        base=hit(A,(x,y,7.))
        gap=.895-float(np.max(np.hypot(Q[:,0]-x,Q[:,1]-y)))
        if not (.20<gap<.23 and Q[:,2].max()>5.30 and Q[:,2].min()<base[2]):
            raise ValueError("Pin misses corresponding aligned eye")
        span.append(gap)
    for i,n in enumerate(HARD):
        Q,R=M[n];dr=np.hypot(Q[:,0]-HINGE[0],Q[:,2]-HINGE[2])
        if not 1.135<dr.min()<1.145 or R.overlap(M[AXLE][1]) or not R.overlap((T if i==1 else A)):
            raise ValueError("Hinge barrel is not attached or has a blocked sleeve "+n)
    if not M[POINT][1].overlap(M[FERRULE][1]) or not M[FERRULE][1].overlap(M[GRIP][1]):
        raise ValueError("The stylus has separated")
    if len(sample("home"))!=11 or [len(ORDER[c]) for c in "home"]!=[3,3,3,2]:
        raise ValueError("Proof word does not match uncontracted English dot positions")
    report=dict(status="passed",format=fmt,solids=len(M),cells=48,guide_clearance_probes=len(f)*5,
      recess_depth_mm=[min(f),max(f)],paper_throat_mm=float(J[:,2].min()-P[:,2].max()),
      minimum_pin_radial_clearance_mm=min(span),scope="Exact archive fit and 288 aligned depressions; no usability certification.")
    with (out/("h428-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def open_pose(angle):
    K=Vector(HINGE)*.001
    return Matrix.Translation(K)@Matrix.Rotation(math.radians(-angle),4,"Y")@Matrix.Translation(-K)

def rounded_rect(cx,cy,w,h,r):
    A=[]
    for j,(i,k) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,12)
        A.extend(np.c_[cx+i*(w/2-r)+r*np.cos(t),cy+k*(h/2-r)+r*np.sin(t)])
    return np.asarray(A)

def cardstock(out,word=False):
    P=Patch();n="Photo only warm cream tactile proof card" if word else "Photo only warm cream writing sheet"
    M=solid(n,(.789,.688,.566),.86)
    if word:
        x0,y0,short=(25.,-19.,True)
        A=rounded_rect(x0,y0,60.,20.4,2.32);z0=.32;z1=.658
    else:
        x0,y0,short=(.8,-5.34,False)
        A=rounded_rect(x0,y0,114.1,45.3,2.25);z0=3.663;z1=3.899
    lo=zring(A,z0);hi=zring(A,z1)
    P.pair(lo,hi);P.fan(lo);P.fan(hi);mesh(n,P.result(),M,False)
    if short:
        for k,(i,c,r) in enumerate(sample("home")):
            x=x0-10.38+i*6.14+c*2.34;y=y0+2.94-r*2.34
            d=lathe(((.731,z1-.04),(.755,z1+.028),(.687,z1+.188),(.574,z1+.329),
                        (.431,z1+.442),(.257,z1+.519),(.11,z1+.540)),(x,y,0))
            mesh("Photo only raised proof dot "+str(k+1),d,M)

def render(out,fmt,view,w="1920",spp="64"):
    V={"hero":((.153,-.225,.226),(-.002,-.004,.026),.180),
       "detail":((.106,-.119,.148),(-.024,-.003,.006),.110),
       "use":((.130,-.199,.202),(.007,-.003,.010),.180),
       "read":((.105,-.206,.232),(-.002,-.005,.012),.187)}
    p,t,s=V[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    if view in ("hero","detail","read"):
        R=open_pose({"hero":43.,"detail":61.,"read":37.}[view])
        for n in (GUIDE,HARD[1]):sc.objects[n].matrix_world=R@sc.objects[n].matrix_world
    if view=="use":
        # All stylus meshes store vertices in the same original local assembly frame.
        for n in (POINT,FERRULE,GRIP):sc.objects[n].matrix_world=handle_pose("use")
        cardstock(out)
    if view=="read":cardstock(out,True)
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.253,.290,.277,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|read [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
